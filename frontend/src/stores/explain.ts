/**
 * AI 提問的狀態（003 tasks T027；FR-001、FR-006、FR-007、FR-009、FR-012、FR-021；data-model §4）。
 *
 * - 只存在頁面記憶體，不寫瀏覽器儲存空間、網址或 log；重新整理即清空。
 * - 命盤換了（或排盤失敗），對話全部清空，並丟棄進行中的回答；同意不受影響。
 * - 沒有回答成功時，問題放回輸入框；危機時整段對話與輸入都清空，由使用者確認後才能繼續。
 */
import { defineStore } from 'pinia';
import { computed, ref, shallowRef, watch } from 'vue';
import {
  askQuestion,
  fetchStatus,
  type ExplainAnswer,
  type ExplainFailure,
  type ExplainStatus,
} from '../api/explain';
import type { components } from '../api/explain.gen';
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
  /** 出現危機文案，使用者確認之前不能提問。 */
  const stopped = ref(false);
  let controller: AbortController | null = null;

  const terms = computed(() => (status.value?.enabled ? status.value.terms : null));
  const isEnabled = computed(() => terms.value !== null);
  const isAgreed = computed(
    () => agreedTermsId.value !== null && agreedTermsId.value === terms.value?.id,
  );
  const usableTurns = computed(() =>
    turns.value.filter(
      ({ answer }) => KINDS_IN_HISTORY.includes(answer.kind) && withPlaceholders(answer) !== '',
    ),
  );
  const isHistoryCut = computed(() => usableTurns.value.length > HISTORY_TURNS);

  function history(): HistoryEntry[] {
    return usableTurns.value.slice(-HISTORY_TURNS).flatMap(({ question, answer }) => [
      { role: 'user' as const, text: question },
      { role: 'assistant' as const, text: withPlaceholders(answer) },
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
      if (outcome.answer.kind === 'crisis') {
        clear();
        stopped.value = true;
        return;
      }
      pending.value = null;
      turns.value = [...turns.value, { question, answer: outcome.answer }];
      return;
    }
    returnQuestion();
    if (outcome.failure.code === 'EXPLAIN_CONSENT_REQUIRED') {
      agreedTermsId.value = null;
      termsChanged.value = true;
      await loadStatus();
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
    stopped.value = false;
  }

  watch(() => chart.response, clear, { flush: 'sync' });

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
    isAgreed,
    isHistoryCut,
    loadStatus,
    agree,
    ask,
    cancel,
    clear,
    resume,
  };
});
