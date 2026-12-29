/**
 * AI 提問與白話報告的狀態（003 tasks T027、T030、T060；FR-001、FR-006、FR-007、FR-009、FR-012、FR-021、
 * FR-023；data-model §4）。
 *
 * - 只存在頁面記憶體，不寫瀏覽器儲存空間、網址或 log；重新整理即清空。
 * - 命盤換了（或排盤失敗），對話與報告全部清空，並丟棄進行中的回答；同意不受影響。
 * - 對話與報告各自進行，取消或清除其中一個不影響另一個。
 * - 重新產生報告時，先前寫好的留到新的寫好為止；取消或失敗都不會弄丟。
 * - 沒有回答成功時，問題放回輸入框；出現危機或保護文案時整段對話與輸入都清空，由使用者確認後才能繼續。
 */
import { defineStore } from 'pinia';
import { computed, ref, shallowRef, watch } from 'vue';
import {
  askQuestion,
  fetchStatus,
  requestReport,
  type ExplainAnswer,
  type ExplainFailure,
  type ExplainReport,
  type ExplainStatus,
} from '../api/explain';
import type { components } from '../api/explain.gen';
import { fixedText, isStopKind, type StopKind } from '../labels/explain';
import { useChartStore } from './chart';

type HistoryEntry = components['schemas']['ExplainTurn'];

export interface Turn {
  readonly question: string;
  readonly answer: ExplainAnswer;
}

export interface FailedQuestion extends ExplainFailure {
  readonly question: string;
  readonly at: Date;
}

export type FailedReport = ExplainFailure & { readonly at: Date };

/** 前文最多 6 則，即 3 組問答。 */
const HISTORY_TURNS = 3;
const KINDS_IN_HISTORY: readonly string[] = ['answer', 'term', 'limited'];

/** 換行與其他控制字元換成空白，並去掉頭尾空白；不截短。 */
export function toOneLine(text: string): string {
  return text.replace(/\p{Cc}+/gu, ' ').trim();
}

/** 還原成後端的佔位代碼格式。 */
function withPlaceholders(answer: ExplainAnswer): string {
  return answer.sections
    .map(({ parts }) =>
      parts
        .map((part) => {
          if (part.type === 'fact') return `{{fact:${part.id}}}`;
          return part.type === 'term' ? `{{term:${part.code}}}` : part.text;
        })
        .join(''),
    )
    .join('\n\n');
}

/**
 * 帶回後端的回答；空字串表示這一回合不帶。
 *
 * 投資的問題只有固定提醒時也要帶（FR-011），否則後端不知道「那明年呢」仍在問投資。
 */
function textInHistory(answer: ExplainAnswer): string {
  if (!KINDS_IN_HISTORY.includes(answer.kind)) return '';
  const text = withPlaceholders(answer);
  if (text !== '' || answer.kind !== 'limited' || answer.limited_reason !== 'investment') {
    return text;
  }
  const reminder = fixedText(answer.kind, answer.limited_reason);
  return reminder ? `${reminder.title}。${reminder.text}` : '';
}

/** 這次沒有寫成的段落，沿用前一份已經寫好的；基準日期不同時不混用。 */
function keepWritten(next: ExplainReport, previous: ExplainReport | null): ExplainReport {
  const dates = [next, previous].map((report) => report?.reference_date ?? null);
  const date = dates[0] ?? dates[1] ?? null;
  if (!previous || dates.some((item) => item !== null && item !== date)) return next;
  const written = new Map(
    previous.sections
      .filter(({ status }) => status !== 'unavailable')
      .map((section) => [section.key, section]),
  );
  return {
    ...next,
    sections: next.sections.map((section) =>
      section.status === 'unavailable' ? (written.get(section.key) ?? section) : section,
    ),
    reference_date: date,
    year_note: next.year_note ?? previous.year_note,
  };
}

export const useExplainStore = defineStore('explain', () => {
  const chart = useChartStore();

  const status = shallowRef<ExplainStatus | null>(null);
  const agreedTermsId = ref<string | null>(null);
  /** 條款在同意之後改變，正在等使用者重新同意。 */
  const termsChanged = ref(false);
  const turns = shallowRef<readonly Turn[]>([]);
  /** 等待回答的問題。 */
  const pending = ref<string | null>(null);
  const failure = shallowRef<FailedQuestion | null>(null);
  const draft = ref('');
  /** 出現危機或保護文案，使用者確認之前不能提問。 */
  const stopped = ref<StopKind | null>(null);
  let controller: AbortController | null = null;

  /** 最近一次的結果；等待、取消或失敗時為 null。 */
  const report = shallowRef<ExplainReport | null>(null);
  /** 最近一份有段落的報告，也就是頁面上看得到的那一份。 */
  const writtenReport = shallowRef<ExplainReport | null>(null);
  const isReportPending = ref(false);
  const reportFailure = shallowRef<FailedReport | null>(null);
  let reportController: AbortController | null = null;

  const terms = computed(() => (status.value?.enabled ? status.value.terms : null));
  const isEnabled = computed(() => terms.value !== null);
  const isBudgetReached = computed(
    () => status.value?.unavailable_code === 'EXPLAIN_BUDGET_REACHED',
  );
  const isAgreed = computed(
    () => agreedTermsId.value !== null && agreedTermsId.value === terms.value?.id,
  );
  const usableTurns = computed(() =>
    turns.value.filter(({ answer }) => textInHistory(answer) !== ''),
  );
  const isHistoryCut = computed(() => usableTurns.value.length > HISTORY_TURNS);

  function history(): HistoryEntry[] {
    return usableTurns.value.slice(-HISTORY_TURNS).flatMap(({ question, answer }) => [
      { role: 'user' as const, text: question },
      { role: 'assistant' as const, text: textInHistory(answer) },
    ]);
  }

  /** 讀不到時保留原來的狀態。 */
  async function loadStatus(): Promise<void> {
    status.value = (await fetchStatus()) ?? status.value;
  }

  function agree(): void {
    agreedTermsId.value = terms.value?.id ?? null;
    termsChanged.value = false;
  }

  /** 條款已經改變：收回同意，讀取新的條款。 */
  async function askConsentAgain(): Promise<void> {
    agreedTermsId.value = null;
    termsChanged.value = true;
    await loadStatus();
  }

  async function ask(text: string): Promise<void> {
    const question = toOneLine(text);
    const chartRequest = chart.request;
    if (!question || !chartRequest || !isAgreed.value) return;
    if (pending.value !== null || stopped.value) return;
    const current = new AbortController();
    controller = current;
    pending.value = question;
    failure.value = null;
    if (toOneLine(draft.value) === question) draft.value = '';

    const outcome = await askQuestion(
      {
        chart_request: chartRequest,
        question,
        history: history(),
        terms_id: agreedTermsId.value,
      },
      current.signal,
    );
    if (current.signal.aborted) return;
    if (outcome.kind === 'answer') {
      const { kind } = outcome.answer;
      if (isStopKind(kind)) {
        clear();
        stopped.value = kind;
        return;
      }
      pending.value = null;
      turns.value = [...turns.value, { question, answer: outcome.answer }];
      return;
    }
    returnQuestion();
    if (outcome.failure.code === 'EXPLAIN_CONSENT_REQUIRED') {
      await askConsentAgain();
      return;
    }
    failure.value = { ...outcome.failure, question, at: new Date() };
  }

  /** 結束等待，問題放回輸入框；使用者已經寫了別的就不蓋掉。 */
  function returnQuestion(): void {
    if (draft.value.trim() === '') draft.value = pending.value ?? '';
    pending.value = null;
  }

  function cancel(): void {
    controller?.abort();
    returnQuestion();
  }

  function clear(): void {
    controller?.abort();
    turns.value = [];
    pending.value = null;
    failure.value = null;
    draft.value = '';
  }

  function resume(): void {
    stopped.value = null;
  }

  /** 只由使用者按下按鈕呼叫（FR-023）。 */
  async function writeReport(): Promise<void> {
    const chartRequest = chart.request;
    if (!chartRequest || !isAgreed.value || isReportPending.value || stopped.value) return;
    cancelReport();
    const current = new AbortController();
    reportController = current;
    isReportPending.value = true;

    const outcome = await requestReport(
      { chart_request: chartRequest, terms_id: agreedTermsId.value },
      current.signal,
    );
    if (current.signal.aborted) return;
    isReportPending.value = false;
    if (outcome.kind === 'answer') {
      report.value = outcome.answer;
      if (outcome.answer.kind === 'answer') {
        writtenReport.value = keepWritten(outcome.answer, writtenReport.value);
      }
    } else if (outcome.failure.code === 'EXPLAIN_CONSENT_REQUIRED') {
      await askConsentAgain();
    } else {
      reportFailure.value = { ...outcome.failure, at: new Date() };
    }
  }

  /** 取消進行中的報告；先前寫好的還在。 */
  function cancelReport(): void {
    reportController?.abort();
    report.value = null;
    isReportPending.value = false;
    reportFailure.value = null;
  }

  watch(
    () => chart.response,
    () => {
      clear();
      cancelReport();
      writtenReport.value = null;
    },
    { flush: 'sync' },
  );

  return {
    status,
    terms,
    agreedTermsId,
    termsChanged,
    turns,
    pending,
    failure,
    draft,
    stopped,
    isEnabled,
    isBudgetReached,
    isAgreed,
    isHistoryCut,
    report,
    writtenReport,
    isReportPending,
    reportFailure,
    loadStatus,
    agree,
    ask,
    cancel,
    clear,
    resume,
    writeReport,
    cancelReport,
  };
});
