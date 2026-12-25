/**
 * 限制說明放在哪裡（FR-061；contracts/ui-simplified-page.md §3）：歷史時區資料依據只說明資料來源，
 * 放進階資料；「只知時辰」已寫在基本資料，沒有別的要說明時也放進階資料；其餘直接顯示。
 */
import type { components } from '../../api/schema.gen';

type Limitation = components['schemas']['Limitation'];

export function placeLimitations(limitations: readonly Limitation[], hasOtherNotices = false) {
  const isNotable = ({ code }: Limitation): boolean =>
    code !== 'HISTORICAL_TZ_DATA_BASIS' && code !== 'MINUTE_UNKNOWN';
  const hasNotable = hasOtherNotices || limitations.some(isNotable);
  const isBackground = ({ code }: Limitation): boolean =>
    code === 'HISTORICAL_TZ_DATA_BASIS' || (code === 'MINUTE_UNKNOWN' && !hasNotable);
  return {
    visible: limitations.filter((limitation) => !isBackground(limitation)),
    advanced: limitations.filter(isBackground),
  };
}
