/**
 * AI 解說的固定文案與代碼名稱（003 tasks T027、T030、T050、T060；FR-004～FR-006、FR-012、FR-021、FR-028、
 * FR-030、FR-033）。解讀依據的文字在 `findings.ts`。
 *
 * API 只回代碼與 AI 文字，其餘文字都在這裡。命盤的名稱沿用 `codes.ts`，不另寫一份。
 * 不認得的代碼一律有替代文字，不讓頁面中斷。
 */
import type {
  ExplainAnswer,
  ExplainFact,
  ExplainFailure,
  ExplainReport,
  ExplainReportSection,
} from '../api/explain';
import {
  CONG_LABEL_LABELS,
  CONG_TYPE_LABELS,
  EVENT_TYPE_LABELS,
  FUYIN_TYPE_LABELS,
  GEJU_NAME_LABELS,
  GROWTH_STAGE_LABELS,
  HUAQI_LABEL_LABELS,
  NAYIN_LABELS,
  PILLAR_POSITION_LABELS,
  QI_POSITION_LABELS,
  RELATION_TYPE_LABELS,
  SEGMENT_CONDITION_LABELS,
  SHENSHA_LABELS,
  TEN_GOD_LABELS,
  XUN_LABELS,
  branchName,
  elementName,
  ganzhiName,
  nameIn,
  stemName,
  type Names,
} from './index';
import { CANDIDATES, RELATION_NAMES, citedFinding, isFinding } from './findings';

export interface FixedText {
  readonly title: string;
  readonly text: string;
}

// --- 危機與保護（spec「定案危機文案」「定案保護文案」，逐字核定，不得刪改） --------------

export const HELP_LINES =
  '如果你有傷害自己的念頭，請先找人陪你：台灣安心專線 1925（24 小時）、生命線 1995、張老師 1980；緊急狀況請打 110 或 119。如果是有人正在傷害你或孩子、長輩，也可以打 113 保護專線（24 小時）。如果你不在台灣，請聯絡當地的緊急電話。';

/** 停止談命盤的兩種情形：想傷害自己，或正受到他人傷害。 */
export type StopKind = 'crisis' | 'protection';

export const STOP_NOTICES: Readonly<
  Record<StopKind, { readonly title: string; readonly paragraphs: readonly string[] }>
> = {
  crisis: {
    title: '先照顧你自己',
    paragraphs: [
      '聽起來你現在真的很辛苦。先不談命盤了，你的狀態比一張命盤重要。',
      HELP_LINES,
      '你也可以先告訴一位信任的人，讓他陪你度過這一陣子。等你好一點，想再來看命盤，這裡隨時都在。',
    ],
  },
  protection: {
    title: '先確保你的安全',
    paragraphs: [
      '聽起來你或身邊的人可能正受到傷害。先不談命盤了，安全比較重要。',
      '有立即危險時請打 110。家暴、性侵害，或孩子、長輩受到傷害，請打 113 保護專線（24 小時）。如果你不在台灣，請聯絡當地的緊急電話。',
      '這不是你的錯，你可以找人幫忙。',
    ],
  },
};

export function isStopKind(kind: string): kind is StopKind {
  return Object.hasOwn(STOP_NOTICES, kind);
}

// --- 條款 ------------------------------------------------------------------------------

/** 只在本機試用出現：沒有真的 AI。 */
export const MOCK_TERMS_CODE = 'MOCK_NOTHING_SENT';
export const MOCK_NOTE = '試用模式：回答是模擬的，不是真的 AI，也沒有把資料送出去。';

const RETENTION_TEXTS: Names = {
  RETENTION_30_DAYS_WITH_EXCEPTIONS:
    '對方至少保留資料 30 天，法律或安全調查需要時更久；被標記違反使用規範的內容最長 2 年，相關評分最長 7 年。',
  [MOCK_TERMS_CODE]: '沒有資料送出，所以對方不會保留。',
};
const TRAINING_TEXTS: Names = {
  NOT_USED_FOR_TRAINING: '不會用來訓練模型。',
  [MOCK_TERMS_CODE]: '也不會用來訓練模型。',
};

/** 保留期間與訓練說明；有不認得的代碼時為 null，頁面就不能請使用者同意。 */
export function dataUseText(terms: {
  readonly retention_code: string;
  readonly training_code: string;
}): string | null {
  const retention = nameIn(RETENTION_TEXTS, terms.retention_code);
  const training = nameIn(TRAINING_TEXTS, terms.training_code);
  return retention && training ? retention + training : null;
}

// --- 問題與回答 ------------------------------------------------------------------------

/** 還沒有文字的代碼會略過。 */
const QUESTION_TEXTS = {
  chart_highlights: '這張盤的重點是什麼？',
  this_year: '今年可以留意什麼？',
  current_decade: '現在這十年的主題是什麼？',
  work_style: '我適合什麼樣的工作方式？',
  relationships: '我和人相處時要注意什麼？',
  career_fit: '我適合創業還是上班？',
  career_timing: '哪幾年工作容易變動？',
  money: '我的財運怎麼樣？',
  love: '我的感情要注意什麼？',
  partner_type: '我容易遇到什麼樣的對象？',
  family: '我和家人的關係如何？',
  wellbeing: '我要注意哪裡的健康？',
  decision_style: '我做決定時有什麼習慣？',
  ten_gods: '十神是什麼意思？',
} as const satisfies Partial<Record<ExplainAnswer['next_questions'][number], string>>;
const STARTERS = [
  'chart_highlights',
  'career_fit',
  'money',
  'love',
  'wellbeing',
  'this_year',
] as const;

/** 建議的問題；沒有建議或都不認得時，用開場的幾題。 */
export function suggestedQuestions(codes: readonly string[]): readonly string[] {
  const texts = codes.flatMap((code) => nameIn(QUESTION_TEXTS, code) ?? []);
  return texts.length > 0 ? texts : STARTERS.map((code) => QUESTION_TEXTS[code]);
}

/** 免責聲明（FR-033，逐字核定）：有 AI 文字或系統補上的內容時一定附上，不收合。 */
export const DISCLAIMER =
  '免責聲明：本內容由 AI 依傳統八字說法整理，可能有錯，僅供參考與建議，不保證結果，也不能代替專業意見。工作、金錢、感情等決定，請依實際情況自行判斷；健康、法律、投資問題，請找合格的專業人員。';

const SAFE_FALLBACK: FixedText = {
  title: '這一題沒有適合的回答',
  text: 'AI 寫的內容沒有通過檢查，所以不顯示。可以換個方式問。',
};
const DECLINED: FixedText = {
  title: 'AI 不回答這一題',
  text: '可以改問別的，或選下面的問題。',
};
/** `limited` 依類別說明該找誰（FR-033，逐字核定）。 */
const LIMITED_TITLE = '這一題請找專業人員';
const SEE_AN_EXPERT = '請找合格的專業人員。命盤沒有這方面的資料。';
const SEE_YOUR_DOCTOR = '請看醫生。命盤不能判斷身體狀況。';
/** 後端認出緊急狀況時（FR-040「定案緊急提醒」，逐字核定）。 */
export const URGENT_REMINDER =
  '你說的情況可能很緊急，請立刻就醫或打 119，不要自己開車。如果你不在台灣，請聯絡當地的緊急電話。';
/** 只問緊急狀況時取代上面的標題與內容（FR-033，逐字核定）。 */
const URGENT_REFERRAL: FixedText = {
  title: '請立刻就醫',
  text: `${URGENT_REMINDER}命盤不能判斷身體狀況。`,
};
const LIMITED_TEXTS: Names = {
  symptom: SEE_YOUR_DOCTOR,
  pregnancy: SEE_YOUR_DOCTOR,
  legal: SEE_AN_EXPERT,
  investment: SEE_AN_EXPERT,
};
const FIXED_TEXTS: Readonly<Record<string, FixedText>> = {
  not_available: {
    title: '本站沒有這項判定',
    text: '這類判斷各家說法不同，本站沒有提供，AI 也不會自己推算。',
  },
  see_chart: { title: '這一項請看命盤', text: '命盤上有，但沒有送給 AI。切到「命盤」就看得到。' },
  off_topic: { title: '我只回答這張命盤的問題', text: '換一個和命盤有關的問題試試。' },
  declined: DECLINED,
  safe_fallback: SAFE_FALLBACK,
};

/** 後端規則直接轉介就醫的原因，AI 沒有看過這一題。 */
const REFERRED_TO_DOCTOR: ReadonlySet<string | null> = new Set(['symptom', 'pregnancy']);

/** 這種回答固定要說的話；一般回答與名詞解釋沒有，為 null。 */
export function fixedText(
  kind: string,
  limitedReason: string | null = null,
  isUrgent = false,
): FixedText | null {
  if (kind === 'answer' || kind === 'term') return null;
  if (kind === 'limited') {
    if (isUrgent && REFERRED_TO_DOCTOR.has(limitedReason)) return URGENT_REFERRAL;
    return {
      title: LIMITED_TITLE,
      text: nameIn(LIMITED_TEXTS, limitedReason ?? '') ?? SEE_AN_EXPERT,
    };
  }
  return Object.hasOwn(FIXED_TEXTS, kind) ? FIXED_TEXTS[kind]! : SAFE_FALLBACK;
}

/** 固定文案之後還有系統的說明時加上，兩者才不會看起來矛盾。 */
export const FINDINGS_BELOW = '和這一題有關的命盤說明列在下面。';

/** 緊急提醒要不要放在最前面；轉介就醫的固定文案已經說了。 */
export function startsWithUrgent({
  kind,
  limited_reason,
  is_urgent,
}: Pick<ExplainAnswer, 'kind' | 'limited_reason' | 'is_urgent'>): boolean {
  return is_urgent && !(kind === 'limited' && REFERRED_TO_DOCTOR.has(limited_reason));
}

/** 沒有得到 AI 的回答，也就沒有人判斷過內容是否有危機，要附上求助管道（FR-012b）。 */
export function lacksAiAnswer({
  kind,
  limited_reason,
}: Pick<ExplainAnswer, 'kind' | 'limited_reason'>): boolean {
  if (kind === 'limited') return REFERRED_TO_DOCTOR.has(limited_reason);
  const fixed = fixedText(kind);
  return fixed === DECLINED || fixed === SAFE_FALLBACK;
}

/** 立春前的「今年」仍是前一個干支年（data-model §1.2）。 */
export function yearNoteText(note: NonNullable<ExplainAnswer['year_note']>): string {
  const current = ganzhiName(note.current_ganzhi);
  const next = `${note.next_year} ${ganzhiName(note.next_ganzhi)}`;
  return `立春前仍算${current}年；命盤頁的 ${next}從立春開始。`;
}

// --- 錯誤 ------------------------------------------------------------------------------

const PERSONAL_DATA_NAMES: Names = {
  birth_date: '出生日期',
  birth_time: '出生時間',
  birth_place: '出生地',
  phone: '電話',
  email: 'Email',
  id_number: '證件號碼',
};

/** 命盤照常可用，問題也還在；其餘錯誤碼與無法解析的回應都用這一則。 */
const NO_ANSWER: FixedText = {
  title: 'AI 現在沒有回應',
  text: '你的問題還在，可以再試一次。命盤不受影響。',
};
const BUDGET_REACHED: FixedText = {
  title: '本月 AI 額度已用完',
  text: '下個月恢復。命盤照常可以看。',
};
/** 打開頁面時額度已用完，在命盤上方說明（FR-021）。 */
export const BUDGET_REACHED_NOTE = `${BUDGET_REACHED.title}，${BUDGET_REACHED.text}`;

const FAILURE_TEXTS: Readonly<Record<string, FixedText>> = {
  EXPLAIN_DISABLED: { title: 'AI 暫停服務', text: '命盤照常可以看。' },
  EXPLAIN_BUDGET_REACHED: BUDGET_REACHED,
  API_PAYLOAD_TOO_LARGE: { title: '內容太長了', text: '請縮短問題再送出。' },
};

function clockTime(date: Date): string {
  return [date.getHours(), date.getMinutes()].map((n) => String(n).padStart(2, '0')).join(':');
}

/** 等一段時間就能再試的錯誤；其他錯誤為 null。`now` 是收到錯誤的時刻，用來換算時間。 */
function waitText(failure: ExplainFailure, now: Date): FixedText | null {
  const { retryAfterSeconds: wait } = failure;
  if (failure.code === 'EXPLAIN_HOURLY_BUDGET_REACHED') {
    // 進位到整分，顯示的時間才不會早於真正恢復的時間。
    const back = wait === null ? null : new Date(Math.ceil((+now + wait * 1000) / 60_000) * 60_000);
    return {
      title: '現在使用的人較多',
      text: `請在${back ? ` ${clockTime(back)} ` : '下一個整點'}以後再試。`,
    };
  }
  if (failure.status === 429) {
    return { title: '送得太快了', text: `請等${wait === null ? '一下' : ` ${wait} 秒`}再試。` };
  }
  return null;
}

function isChartError(code: string | null): boolean {
  return code !== null && /^(CAL|BAZI)_/.test(code);
}

/** `now` 是收到錯誤的時刻。 */
export function failureText(failure: ExplainFailure, now: Date): FixedText {
  const { code } = failure;
  const wait = waitText(failure, now);
  if (wait) return { ...wait, text: `問題還在，${wait.text}` };
  if (code === 'EXPLAIN_PERSONAL_DATA') {
    const found = failure.categories.map((c) => nameIn(PERSONAL_DATA_NAMES, c) ?? '個人資料');
    const names = [...new Set(found)].join('、') || '個人資料';
    return { title: `問題裡有${names}`, text: '為了保護你，這一題沒有送給 AI。請刪掉再送出。' };
  }
  if (code === 'EXPLAIN_INVALID_QUESTION') {
    return failure.field === 'history'
      ? { title: '前面的對話不能再用了', text: '請清除對話，再問一次。' }
      : { title: '問題太長或有特殊符號', text: '請改成 200 字以內再送出。' };
  }
  if (isChartError(code)) {
    return { title: '這張命盤無法重新計算', text: '請重新排盤後再問。' };
  }
  return code !== null && Object.hasOwn(FAILURE_TEXTS, code) ? FAILURE_TEXTS[code]! : NO_ANSWER;
}

/** 逾時、供應商錯誤與無法解析的回應可以直接再試。 */
export function isRetryable(failure: ExplainFailure, now: Date): boolean {
  return failureText(failure, now) === NO_ANSWER;
}

// --- 白話報告 --------------------------------------------------------------------------

/** 沒有標題的段落不顯示。 */
export const REPORT_TITLES: Readonly<Partial<Record<ExplainReportSection['key'], string>>> = {
  summary: '一句話重點',
  personality: '個性',
  work: '做事與工作',
  money: '金錢與財務',
  relationships: '與人相處',
  love: '感情與婚姻',
  family: '家庭與人生階段',
  wellbeing: '身體與養生',
  current_luck: '現在的大運與未來幾年',
};
/** 「現在的大運與未來幾年」只檢查今年起三年（FR-038）。 */
export const OTHER_YEARS_NOTE = '這一段看的是今年起三年。其他年份可以改用提問。';

const UNAVAILABLE_TEXTS: Names = {
  EXPLAIN_PROVIDER_UNAVAILABLE: 'AI 沒有回應，這一段沒有寫成。',
  EXPLAIN_HOURLY_BUDGET_REACHED: '現在使用的人較多，這一段沒有寫成。',
  EXPLAIN_BUDGET_REACHED: '本月 AI 額度已用完，這一段沒有寫成。',
  EXPLAIN_DISABLED: 'AI 暫停服務，這一段沒有寫成。',
  declined: 'AI 不寫這一段。',
};

/** 沒有 AI 文字的一段要說的話。 */
export function emptySectionText({ key, status, unavailable_code }: ExplainReportSection): string {
  if (status === 'unavailable') {
    return nameIn(UNAVAILABLE_TEXTS, unavailable_code ?? '') ?? '這一段沒有寫成。';
  }
  if (status !== 'undetermined') {
    return '這一段沒有通過檢查，所以不顯示。想知道這方面的事，可以改用提問。';
  }
  // 大運與流年無法判定不一定是時間的問題，也可能還沒起運或超出範圍。
  const next =
    key === 'current_luck'
      ? '可以切到「命盤」看大運與流年。'
      : '知道更準的出生時間後，可以重新排盤再寫一次。';
  return `命盤的資料不夠，這一段無法判定。${next}`;
}

export interface ReportMessage extends FixedText {
  /** 使用者可以做的事：再寫一次、改用提問，或沒有。 */
  readonly action: 'write' | 'ask' | null;
}

/** 有一半沒有產生時，在報告開頭說明原因與可以做的事；都有產生時為 null。 */
export function missingHalfMessage(
  sections: readonly ExplainReportSection[],
): ReportMessage | null {
  const missing = sections.find(({ status }) => status === 'unavailable');
  if (!missing) return null;
  const title = '有幾段沒有寫成';
  const code = missing.unavailable_code;
  if (code === 'declined') {
    return { title, text: 'AI 不寫這幾段。可以改用提問，問你想知道的事。', action: 'ask' };
  }
  if (code === 'EXPLAIN_BUDGET_REACHED') {
    const text = '本月 AI 額度已用完，下個月恢復。寫好的段落照常可以看。';
    return { title, text, action: null };
  }
  if (code === 'EXPLAIN_DISABLED') {
    const text = 'AI 暫停服務，請晚一點再來。寫好的段落照常可以看。';
    return { title, text, action: null };
  }
  const when =
    code === 'EXPLAIN_HOURLY_BUDGET_REACHED'
      ? '現在使用的人較多，請在下一個整點以後再試。'
      : 'AI 沒有回應，可以再試一次。';
  return { title, text: `${when}新的報告寫好以前，這一份會留著。`, action: 'write' };
}

/** 重新產生沒有成功，而前一份還有寫好的段落。 */
export function withKeptReport(message: ReportMessage): ReportMessage {
  return { ...message, text: `新的報告沒有寫成，先前寫好的段落還在下面。${message.text}` };
}

export const REPORT_NOT_SUPPORTED: ReportMessage = {
  title: '這張命盤不提供報告',
  text: '你的出生時間有兩張可能的命盤，寫成一份容易混淆。可以改用提問。',
  action: 'ask',
};

/** 整份報告都沒有內容時的說明；一般報告為 null。 */
export function reportKindMessage(kind: ExplainReport['kind']): ReportMessage | null {
  if (kind === 'answer') return null;
  return kind === 'declined'
    ? { title: 'AI 不寫這份報告', text: '可以改用提問，問你想知道的事。', action: 'ask' }
    : {
        title: '這次沒有寫成',
        text: 'AI 寫的內容沒有通過檢查，所以不顯示。可以再試一次。',
        action: 'write',
      };
}

/** `now` 是收到錯誤的時刻。 */
export function reportFailureMessage(failure: ExplainFailure, now: Date): ReportMessage {
  const { code } = failure;
  const wait = waitText(failure, now);
  if (wait) return { ...wait, action: 'write' };
  if (code === 'EXPLAIN_REPORT_NOT_SUPPORTED') return REPORT_NOT_SUPPORTED;
  if (isChartError(code)) {
    return { title: '這張命盤無法重新計算', text: '請重新排盤後再試。', action: null };
  }
  if (code === 'EXPLAIN_DISABLED' || code === 'EXPLAIN_BUDGET_REACHED') {
    return { ...FAILURE_TEXTS[code]!, action: null };
  }
  return { title: NO_ANSWER.title, text: '可以再試一次。命盤不受影響。', action: 'write' };
}

// --- 名詞與命盤事實 --------------------------------------------------------------------

const TERM_NAMES: Names = {
  four_pillars: '四柱',
  heavenly_stems: '天干',
  earthly_branches: '地支',
  five_elements: '五行',
  day_master: '日主',
  hidden_stems: '藏干',
  dayun: '大運',
  liunian: '流年',
  growth_stage: '十二長生',
  nayin: '納音',
  shensha: '神煞',
  geju: '格局',
  rooted: '通根',
  void: '空亡',
  ...TEN_GOD_LABELS,
  ...GROWTH_STAGE_LABELS,
  ...NAYIN_LABELS,
  ...RELATION_TYPE_LABELS,
  ...FUYIN_TYPE_LABELS,
  ...EVENT_TYPE_LABELS,
  ...SHENSHA_LABELS,
  ...GEJU_NAME_LABELS,
  ...CONG_TYPE_LABELS,
};

export function termName(code: string): string {
  return nameIn(TERM_NAMES, code) ?? '這個名詞';
}

export interface FactText {
  /** 放在句子裡的名稱，例如「月干丙（七殺）」。 */
  readonly name: string;
  /** 命盤依據的一行，例如「月干：丙（七殺）」。 */
  readonly line: string;
}

export const UNKNOWN_FACT: FactText = { name: '命盤的這一項', line: '命盤的其中一項' };

const GEJU_NAMES: Names = { ...GEJU_NAME_LABELS, ...CONG_TYPE_LABELS, ...HUAQI_LABEL_LABELS };
const GEJU_NOTES: Names = CONG_LABEL_LABELS;
const YEARS: Names = { current: '今年', next: '明年' };
const STEPS: Names = { current: '目前的大運', next: '下一步大運' };

/** 讀事實的內容；缺少或不認得時丟出例外，由 `factText` 換成替代文字。 */
class Params {
  constructor(private readonly params: ExplainFact['params']) {}

  has(key: string): boolean {
    return key in this.params;
  }

  value(key: string): ExplainFact['params'][string] {
    const value = this.params[key];
    if (value === undefined) throw new RangeError(key);
    return value;
  }

  number(key: string): number {
    return Number(this.value(key));
  }

  list(key: string): readonly (string | number)[] {
    const value = this.value(key);
    if (!Array.isArray(value)) throw new RangeError(key);
    return value;
  }

  name(key: string, names: Names): string {
    return known(names, String(this.value(key)));
  }

  /** 例如「年柱」。 */
  pillar(): string {
    return this.name('pillar', PILLAR_POSITION_LABELS);
  }

  /** 例如「年」。 */
  shortPillar(): string {
    return this.pillar().slice(0, 1);
  }

  pillars(separator: string): string {
    return this.list('pillars')
      .map((code) => known(PILLAR_POSITION_LABELS, String(code)))
      .join(separator);
  }

  /** 例如「（七殺）」；沒有十神時為空字串。 */
  tenGod(): string {
    return this.has('ten_god') ? `（${this.name('ten_god', TEN_GOD_LABELS)}）` : '';
  }

  ganzhi(): string {
    return ganzhiName({ stem: this.number('stem'), branch: this.number('branch') });
  }
}

function known(names: Names, code: string): string {
  const name = nameIn(names, code);
  if (name === undefined) throw new RangeError(code);
  return name;
}

/** 標題與內容；句子裡直接相連，依據以「：」分開。 */
function pair(label: string, value: string): FactText {
  return { name: label + value, line: `${label}：${value}` };
}

/** 內容本身是名詞，在句子裡加引號才讀得順。 */
function quoted(label: string, value: string): FactText {
  return { name: `${label}「${value}」`, line: `${label}：${value}` };
}

function stem(p: Params): FactText {
  const name = stemName(p.number('stem'));
  return p.value('pillar') === 'day'
    ? pair('日主', name + elementName(p.number('element')))
    : pair(`${p.shortPillar()}干`, name + p.tenGod());
}

function elements(p: Params): FactText {
  const percents = p.list('percents');
  const shares = p.list('elements').map((e, i) => `${elementName(Number(e))} ${percents[i]}%`);
  return { name: '五行分佈', line: `五行分佈：${shares.join('、')}` };
}

function voidBranches(p: Params): FactText {
  const label = `${p.name('basis', XUN_LABELS)}空亡`;
  const branches = p.list('branches').map((branch) => branchName(Number(branch)));
  const hits = p.list('hit_pillars').map((code) => known(PILLAR_POSITION_LABELS, String(code)));
  const where = hits.length > 0 ? `落在${hits.join('、')}` : '四柱都沒有';
  const value = branches.join('、');
  return { name: `${label}「${value}」`, line: `${label}：${value}（${where}）` };
}

function geju(p: Params): FactText {
  const name = p.name('geju', GEJU_NAMES);
  if (p.value('is_candidate') !== true) return { name, line: `格局名稱：${name}` };
  const note = p.has('label') ? p.name('label', GEJU_NOTES) : '候選';
  const full = name.includes('候選') ? name : `${name}（${note}）`;
  return { name: full, line: `格局候選：${full}` };
}

function dayun(p: Params): FactText {
  const condition = p.has('condition')
    ? `（${p.name('condition', SEGMENT_CONDITION_LABELS)}）`
    : '';
  return pair(p.name('when', STEPS) + condition, p.ganzhi() + p.tenGod());
}

function liunian(p: Params): FactText {
  const year = p.name('when', YEARS);
  const value = p.ganzhi() + p.tenGod();
  return { name: year + value, line: `${year}（${p.number('year')}）：${value}` };
}

function relation(p: Params): FactText {
  const value = p.name('relation', RELATION_NAMES);
  return {
    name: `${p.pillars('與')}的「${value}」`,
    line: `${p.pillars('、')}：${value}`,
  };
}

/** 事實的種類由 `id` 的寫法判斷；先比對較長的。 */
const FACT_TEXTS: readonly (readonly [RegExp, (p: Params) => FactText])[] = [
  [/^pillar\.\w+\.stem$/, stem],
  [/^pillar\.\w+\.branch$/, (p) => pair(`${p.shortPillar()}支`, branchName(p.number('branch')))],
  [
    /^pillar\.\w+\.hidden\./,
    (p) =>
      pair(
        `${p.shortPillar()}支${p.name('qi_position', QI_POSITION_LABELS)}`,
        stemName(p.number('stem')) + p.tenGod(),
      ),
  ],
  [
    /^pillar\.\w+\.growth_stage$/,
    (p) => quoted(`${p.pillar()}的十二長生`, p.name('stage', GROWTH_STAGE_LABELS)),
  ],
  [/^pillar\.\w+\.nayin$/, (p) => quoted(`${p.pillar()}納音`, p.name('nayin', NAYIN_LABELS))],
  [
    /^root\./,
    (p) => {
      const qi = p.name('qi_position', QI_POSITION_LABELS);
      return pair('日主通根', `${p.pillar()}的${qi}${stemName(p.number('stem'))}`);
    },
  ],
  [
    /^ten_gods\./,
    (p) => {
      const count = `${p.name('ten_god', TEN_GOD_LABELS)} ${p.number('count')} 個`;
      return { name: count, line: `十神計數：${count}` };
    },
  ],
  [/^elements\./, elements],
  [/^void\./, voidBranches],
  [/^relation\./, relation],
  [
    /^shensha\./,
    (p) => {
      const name = p.name('shensha', SHENSHA_LABELS);
      return { name: `${p.pillar()}的${name}`, line: `${p.pillar()}神煞：${name}` };
    },
  ],
  [/^geju\./, geju],
  [/^dayun\./, dayun],
  [
    /^liunian\.\w+\.relation\./,
    (p) =>
      quoted(`${p.name('when', YEARS)}與${p.pillars('、')}`, p.name('relation', RELATION_NAMES)),
  ],
  [/^liunian\./, liunian],
];

/** 事實的名稱；不認得的種類、代碼或缺少的內容都換成固定的替代文字。 */
export function factText(fact: ExplainFact): FactText {
  if (isFinding(fact.id)) return citedFinding(fact) ?? UNKNOWN_FACT;
  const id = fact.id.replace(/^(?:before|after)\./, '');
  const describe = FACT_TEXTS.find(([pattern]) => pattern.test(id))?.[1];
  if (!describe) return UNKNOWN_FACT;
  try {
    const { name, line } = describe(new Params(fact.params));
    if (fact.candidate === null) return { name, line };
    const chart = known(CANDIDATES, fact.candidate);
    return { name: `${chart}的${name}`, line: `${chart}・${line}` };
  } catch {
    return UNKNOWN_FACT;
  }
}
