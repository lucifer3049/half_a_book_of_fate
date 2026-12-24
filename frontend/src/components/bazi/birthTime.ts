/**
 * 出生時間的輸入（tasks T217；FR-056）：時刻，或不確定幾點時的時辰選單。只檢查有沒有填完整，
 * 時刻是否存在由後端判定（FR-057）。
 */
import type { components } from '../../api/schema.gen';

type TimeInput = components['schemas']['TimeInput'];

interface ShichenChoice {
  readonly value: string;
  readonly label: string;
  readonly input: TimeInput;
}

function shichen(value: string, branch: number, label: string): ShichenChoice {
  return { value, label, input: { precision: 'shichen', branch, zi_part: null } };
}

/** 子時跨越午夜，分成早子時與晚子時兩項；依一天的先後排列。 */
export const SHICHEN_CHOICES: readonly ShichenChoice[] = [
  { value: 'unknown', label: '完全不知道', input: { precision: 'unknown' } },
  {
    value: 'early_zi',
    label: '早子時（00:00–01:00）',
    input: { precision: 'shichen', branch: 0, zi_part: 'early' },
  },
  shichen('chou', 1, '丑時（01:00–03:00）'),
  shichen('yin', 2, '寅時（03:00–05:00）'),
  shichen('mao', 3, '卯時（05:00–07:00）'),
  shichen('chen', 4, '辰時（07:00–09:00）'),
  shichen('si', 5, '巳時（09:00–11:00）'),
  shichen('wu', 6, '午時（11:00–13:00）'),
  shichen('wei', 7, '未時（13:00–15:00）'),
  shichen('shen', 8, '申時（15:00–17:00）'),
  shichen('you', 9, '酉時（17:00–19:00）'),
  shichen('xu', 10, '戌時（19:00–21:00）'),
  shichen('hai', 11, '亥時（21:00–23:00）'),
  {
    value: 'late_zi',
    label: '晚子時（23:00–24:00）',
    input: { precision: 'shichen', branch: 0, zi_part: 'late' },
  },
];

/** `HH:MM` 以外（含空白）為 null。 */
export function parseClockTime(raw: string): TimeInput | null {
  const match = /^([01]\d|2[0-3]):([0-5]\d)$/.exec(raw.trim());
  if (!match) return null;
  return { precision: 'minute', hour: Number(match[1]), minute: Number(match[2]) };
}

export function parseShichen(value: string): TimeInput | null {
  return SHICHEN_CHOICES.find((choice) => choice.value === value)?.input ?? null;
}
