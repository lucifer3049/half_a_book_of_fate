/**
 * 「這題不用選」的判斷（tasks T239；FR-077；SC-026；research R-31；contracts/ui-easy-input.md §6.2）。
 * 只比對固定範圍，不推算節氣、時辰或命盤；範圍外或不確定時一律回傳 false，題目照常顯示。
 *
 * 界限抄自 `specs/002-bazi-chart/contracts/option-relevance.json`（部署時只有 `frontend/`，不能直接
 * 匯入），`optionRelevance.spec.ts` 檢查兩者相同，後端測試證明範圍內兩種設定的四柱相同。
 */
import type { components } from '../../api/schema.gen';
import { SHICHEN_CHOICES } from './birthTime';

type BaziChartRequest = components['schemas']['BaziChartRequest'];
type TimeInput = components['schemas']['TimeInput'];

export const OPTION_RELEVANCE = {
  late_zi_day: {
    clock_from: '03:00',
    clock_to: '21:59',
    shichen: ['yin', 'mao', 'chen', 'si', 'wu', 'wei', 'shen', 'you', 'xu'],
  },
  year_boundary: {
    gregorian_months: { from: 3, to: 12 },
    lunar_months: { from: 2, to: 10 },
  },
} as const;

/** 判斷需要的出生資料；還沒讀出來的為 null。 */
export interface BirthFacts {
  readonly calendar: 'gregorian' | 'lunar';
  readonly month: number | null;
  readonly time: TimeInput | null;
  /** 換成太陽時間；選了而還沒生效也算。 */
  readonly isSolarTime: boolean;
}

function twoDigits(value: number): string {
  return String(value).padStart(2, '0');
}

function isIrrelevantTime(time: TimeInput): boolean {
  const { clock_from, clock_to, shichen } = OPTION_RELEVANCE.late_zi_day;
  if (time.precision === 'minute') {
    const clock = `${twoDigits(time.hour)}:${twoDigits(time.minute)}`;
    return clock >= clock_from && clock <= clock_to;
  }
  if (time.precision === 'unknown') return false;
  const choice = SHICHEN_CHOICES.find(
    ({ input }) =>
      input.precision === 'shichen' &&
      input.branch === time.branch &&
      input.zi_part === time.zi_part,
  );
  return choice !== undefined && (shichen as readonly string[]).includes(choice.value);
}

/** 兩種晚子時設定的四柱一定相同。 */
export function isLateZiIrrelevant({ time, isSolarTime }: BirthFacts): boolean {
  return !isSolarTime && time !== null && isIrrelevantTime(time);
}

/** 兩種年界的四柱一定相同。 */
export function isYearBoundaryIrrelevant({ calendar, month }: BirthFacts): boolean {
  if (month === null) return false;
  const { gregorian_months, lunar_months } = OPTION_RELEVANCE.year_boundary;
  const { from, to } = calendar === 'lunar' ? lunar_months : gregorian_months;
  return month >= from && month <= to;
}

/** 已送出的請求；設定的改動會套用到它的命盤。 */
export function factsOfRequest(request: BaziChartRequest): BirthFacts {
  const isLunar = request.calendar === 'lunar';
  const date = isLunar ? request.lunar_date : request.gregorian_date;
  return {
    calendar: isLunar ? 'lunar' : 'gregorian',
    month: date?.month ?? null,
    time: request.time,
    isSolarTime: request.calendar_settings?.true_solar_time === 'on',
  };
}
