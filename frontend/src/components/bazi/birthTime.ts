/**
 * 出生時間的輸入（tasks T217、T239；FR-056、FR-076；research R-30；contracts/ui-easy-input.md §3）：
 * 直接打字的時刻加上午／下午，或不確定幾點時的時辰選單。只整理格式，時刻是否存在由後端判定
 * （FR-057）。
 */
import type { components } from '../../api/schema.gen';
import type { Reading } from './birthDate';
import { toHalfWidth } from './halfWidth';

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
    label: '00:00–01:00（早子時）',
    input: { precision: 'shichen', branch: 0, zi_part: 'early' },
  },
  shichen('chou', 1, '01:00–03:00（丑時）'),
  shichen('yin', 2, '03:00–05:00（寅時）'),
  shichen('mao', 3, '05:00–07:00（卯時）'),
  shichen('chen', 4, '07:00–09:00（辰時）'),
  shichen('si', 5, '09:00–11:00（巳時）'),
  shichen('wu', 6, '11:00–13:00（午時）'),
  shichen('wei', 7, '13:00–15:00（未時）'),
  shichen('shen', 8, '15:00–17:00（申時）'),
  shichen('you', 9, '17:00–19:00（酉時）'),
  shichen('xu', 10, '19:00–21:00（戌時）'),
  shichen('hai', 11, '21:00–23:00（亥時）'),
  {
    value: 'late_zi',
    label: '23:00–24:00（晚子時）',
    input: { precision: 'shichen', branch: 0, zi_part: 'late' },
  },
];

export function parseShichen(value: string): TimeInput | null {
  return SHICHEN_CHOICES.find((choice) => choice.value === value)?.input ?? null;
}

export type Half = 'am' | 'pm';

export interface ClockEntry {
  readonly text: string;
  readonly half: Half | null;
  /** 由文字自動選的上午／下午只屬於那次輸入，改了文字就重新判斷。 */
  readonly isHalfAutomatic: boolean;
  /** 使用者選過，但被 24 小時制的寫法取代；重新選之前，不再由前導 0 自動選上午。 */
  readonly isChoiceReplaced: boolean;
}

export const EMPTY_CLOCK: ClockEntry = {
  text: '',
  half: null,
  isHalfAutomatic: false,
  isChoiceReplaced: false,
};

/** 文字裡的幾點幾分，還沒考慮上午／下午。 */
interface Clock {
  readonly kind: 'clock';
  readonly hour: number;
  readonly minute: number;
  /** `01`～`09` 的寫法。 */
  readonly hasLeadingZero: boolean;
}

/** `partial`：現在讀不懂，但再打一碼可能就懂了（`183` → `1830`）。 */
type ParsedClock = Clock | { readonly kind: 'incomplete' | 'partial' | 'unreadable' };

const HINT = '直接打數字，630 就是 6:30；也可以打 1830。';
const UNREADABLE = '這個時間讀不懂，請檢查幾點幾分。';

function parseClock(raw: string): ParsedClock {
  const text = toHalfWidth(raw).replace(/\s+/g, '');
  // `053` 多半是 `0530` 還沒打完。
  if (/^(?:\d{0,2}|0\d{2}|\d{1,2}[:.點]\d?)$/.test(text)) return { kind: 'incomplete' };
  const [, hourText = '', minuteText] =
    /^(\d{1,2})[:.點](\d{2})分?$/.exec(text) ?? /^(\d{1,2})(\d{2})$/.exec(text) ?? [];
  if (minuteText === undefined) return { kind: 'unreadable' };
  const [hour, minute] = [Number(hourText), Number(minuteText)];
  if (hour <= 23 && minute <= 59) {
    return { kind: 'clock', hour, minute, hasLeadingZero: /^0[1-9]$/.test(hourText) };
  }
  const canBecomeClock = /^(?:1\d|2[0-3])[0-5]$/.test(text);
  return { kind: canBecomeClock ? 'partial' : 'unreadable' };
}

/** 24 小時制的寫法（0 或 13～23 時）自己就說明了上午或下午；其他寫法為 null。 */
function halfIn24HourClock({ hour }: Clock): Half | null {
  if (hour === 0) return 'am';
  return hour > 12 ? 'pm' : null;
}

function clockText(hour: number, minute: number): string {
  return `${hour % 12 || 12}:${String(minute).padStart(2, '0')}`;
}

/** 使用者改了文字。 */
export function typeClock(entry: ClockEntry, text: string): ClockEntry {
  const chosenHalf = entry.isHalfAutomatic ? null : entry.half;
  const { isChoiceReplaced } = entry;
  const clock = parseClock(text);
  if (clock.kind === 'clock') {
    const written = halfIn24HourClock(clock);
    if (written) {
      return {
        text,
        half: written,
        isHalfAutomatic: true,
        isChoiceReplaced: isChoiceReplaced || chosenHalf !== null,
      };
    }
    if (clock.hasLeadingZero && !chosenHalf && !isChoiceReplaced) {
      return { text, half: 'am', isHalfAutomatic: true, isChoiceReplaced };
    }
  }
  return { text, half: chosenHalf, isHalfAutomatic: false, isChoiceReplaced };
}

/** 使用者選了上午或下午；與 24 小時制的寫法不合時，文字改成 12 小時制。 */
export function chooseHalf(entry: ClockEntry, half: Half): ClockEntry {
  const clock = parseClock(entry.text);
  const written = clock.kind === 'clock' ? halfIn24HourClock(clock) : null;
  if (written === half) return { ...entry, half, isHalfAutomatic: true, isChoiceReplaced: true };
  const text = clock.kind === 'clock' && written ? clockText(clock.hour, clock.minute) : entry.text;
  return { text, half, isHalfAutomatic: false, isChoiceReplaced: false };
}

/** 還沒打完、讀不懂，或還沒選上午／下午時為 null。 */
export function readClock({ text, half }: ClockEntry): TimeInput | null {
  const clock = parseClock(text);
  if (clock.kind !== 'clock' || !half) return null;
  const { hour, minute } = clock;
  const isWrittenIn24Hours = halfIn24HourClock(clock) !== null;
  return {
    precision: 'minute',
    hour: isWrittenIn24Hours ? hour : (hour % 12) + (half === 'pm' ? 12 : 0),
    minute,
  };
}

/** 有寫幾點幾分，只差上午／下午。 */
export function isHalfMissing({ text, half }: ClockEntry): boolean {
  return parseClock(text).kind === 'clock' && !half;
}

function periodOf(hour: number): string {
  if (hour === 0) return '半夜';
  if (hour < 5) return '凌晨';
  if (hour < 12) return '上午';
  if (hour === 12) return '中午';
  return hour < 18 ? '下午' : '晚上';
}

export function clockStatus(entry: ClockEntry, hasLeft: boolean): Reading {
  const time = readClock(entry);
  if (time?.precision === 'minute') {
    const note = time.hour === 0 ? '（這一天剛開始）' : '';
    const text = `${periodOf(time.hour)} ${clockText(time.hour, time.minute)}${note}`;
    return { isRead: true, text };
  }
  const clock = parseClock(entry.text);
  if (clock.kind === 'clock') {
    return { isRead: false, text: `${clockText(clock.hour, clock.minute)}，請選上午或下午。` };
  }
  const isUnreadable = clock.kind === 'unreadable' || (clock.kind === 'partial' && hasLeft);
  return { isRead: false, text: isUnreadable ? UNREADABLE : HINT };
}
