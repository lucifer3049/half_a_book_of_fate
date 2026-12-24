/**
 * 限制說明放在哪裡（FR-061；contracts/ui-simplified-page.md §3）：歷史時區資料依據只說明資料來源，
 * 放進階資料；其餘直接顯示。
 */
import type { components } from '../../api/schema.gen';

type Limitation = components['schemas']['Limitation'];

export function placeLimitations(limitations: readonly Limitation[]) {
  const isBackground = ({ code }: Limitation): boolean => code === 'HISTORICAL_TZ_DATA_BASIS';
  return {
    visible: limitations.filter((limitation) => !isBackground(limitation)),
    advanced: limitations.filter(isBackground),
  };
}
