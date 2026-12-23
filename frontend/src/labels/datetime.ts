/**
 * 日期時刻的寫法（tasks T149；FR-055、FR-060）：一律寫到分。只改寫後端給的值，
 * 不查時區資料，也不受裝置時區影響。
 */
import type { components } from '../api/schema.gen';

type S = components['schemas'];

const DAY_MS = 86_400_000;

/** 後端的當地時刻 `YYYY-MM-DDTHH:MM:SS`（可帶偏移）寫成「YYYY-MM-DD HH:MM」。 */
export function localDateTime(value: S['LocalDateTime']): string {
  return value.slice(0, 16).replace('T', ' ');
}

/** UTC 時刻以後端給的偏移（`±HH:MM`，早期地方時另帶 `:SS`）寫成當地時刻；秒捨去。 */
export function instantAtOffset(instantUtc: S['InstantUtc'], utcOffset: S['UtcOffset']): string {
  const [hours = 0, minutes = 0, seconds = 0] = utcOffset.slice(1).split(':').map(Number);
  const offsetMs = ((hours * 60 + minutes) * 60 + seconds) * 1000;
  const localMs = Date.parse(instantUtc) + (utcOffset.startsWith('-') ? -offsetMs : offsetMs);
  return localDateTime(new Date(localMs).toISOString());
}

/** 當地時刻「YYYY-MM-DD HH:MM」所在民用日的終點：次日 00:00。 */
export function endOfCivilDay(local: string): string {
  const dayStart = Date.parse(`${local.slice(0, 10)}T00:00:00Z`);
  return localDateTime(new Date(dayStart + DAY_MS).toISOString());
}
