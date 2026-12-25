/**
 * 出生時間（tasks T249；FR-056、FR-076；contracts/ui-easy-input.md §3）：時辰選單，與選填的幾點幾分。
 * 選單上的時辰是固定的鐘錶時段，不是命盤的時辰；時刻是否存在、命盤屬於哪個時辰都由後端判定
 * （FR-055、FR-057）。
 */
import type { components } from '../../api/schema.gen';

type TimeInput = components['schemas']['TimeInput'];

interface TimeChoice {
  readonly value: string;
  readonly label: string;
  readonly input: TimeInput;
  /** 選了才在下方說明；一般的時辰不需要。 */
  readonly note?: string;
}

function shichen(value: string, branch: number, label: string): TimeChoice {
  return { value, label, input: { precision: 'shichen', branch, zi_part: null } };
}

/** 依一天的先後排列；子時分成早子時與晚子時。 */
export const SHICHEN_CHOICES: readonly TimeChoice[] = [
  {
    value: 'early_zi',
    label: '半夜 12–1 點（早子時）',
    input: { precision: 'shichen', branch: 0, zi_part: 'early' },
    note: '這是生日當天剛開始的時候。',
  },
  shichen('chou', 1, '凌晨 1–3 點（丑時）'),
  shichen('yin', 2, '凌晨 3–5 點（寅時）'),
  shichen('mao', 3, '上午 5–7 點（卯時）'),
  shichen('chen', 4, '上午 7–9 點（辰時）'),
  shichen('si', 5, '上午 9–11 點（巳時）'),
  shichen('wu', 6, '中午 11–1 點（午時）'),
  shichen('wei', 7, '下午 1–3 點（未時）'),
  shichen('shen', 8, '下午 3–5 點（申時）'),
  shichen('you', 9, '下午 5–7 點（酉時）'),
  shichen('xu', 10, '晚上 7–9 點（戌時）'),
  shichen('hai', 11, '晚上 9–11 點（亥時）'),
  {
    value: 'late_zi',
    label: '晚上 11–12 點（晚子時）',
    input: { precision: 'shichen', branch: 0, zi_part: 'late' },
    note: '這是生日當天快結束的時候。',
  },
  {
    value: 'unknown',
    label: '不知道',
    input: { precision: 'unknown' },
    note: '時柱等內容會標示「無法判定」。',
  },
];

export function findChoice(value: string): TimeChoice | undefined {
  return SHICHEN_CHOICES.find((choice) => choice.value === value);
}

/** `<input type="time">` 的值（`HH:MM`）；沒填時為 null。 */
export function readClock(text: string): { readonly hour: number; readonly minute: number } | null {
  const [hour, minute] = text.split(':').map(Number);
  return hour === undefined || minute === undefined ? null : { hour, minute };
}

/** 這個整點在選單上屬於哪一項。 */
export function choiceOfHour(hour: number): string {
  return SHICHEN_CHOICES[Math.ceil(hour / 2)]!.value;
}
