/**
 * T118（CulturalNotice）：傳統文化提示固定顯示、不可關閉（FR-064；SC-015）。
 *
 * 資料來源：`bazi-18-1-default.json` 的 `meta.notice_codes`（`TRADITIONAL_CULTURE_REFERENCE`）；
 * 提示文案抄自 spec FR-064 例句「傳統命理僅供文化參考與自我探索，結果為傾向而非斷言」。
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import CulturalNotice from '../../src/components/bazi/CulturalNotice.vue';

type BaziChartResponse = components['schemas']['BaziChartResponse'];

const CHARTS = import.meta.glob<BaziChartResponse>('../fixtures/bazi-*.json', {
  eager: true,
  import: 'default',
});
const NOTICE_CODES = CHARTS['../fixtures/bazi-18-1-default.json']!.meta.notice_codes;
const NOTICE_TEXT = '傳統命理僅供文化參考與自我探索，結果為傾向而非斷言';

describe('CulturalNotice（T118）', () => {
  it('顯示後端提示代碼對應的傳統文化提示', () => {
    expect(NOTICE_CODES).toEqual(['TRADITIONAL_CULTURE_REFERENCE']);
    const wrapper = mount(CulturalNotice, { props: { noticeCodes: NOTICE_CODES } });
    expect(wrapper.text()).toContain(NOTICE_TEXT);
    expect(wrapper.find('[role="note"]').exists()).toBe(true);
  });

  it('提示代碼清單為空時仍固定顯示（不可省略）', () => {
    const wrapper = mount(CulturalNotice, { props: { noticeCodes: [] } });
    expect(wrapper.text()).toContain(NOTICE_TEXT);
  });

  it('不可關閉：沒有按鈕、連結、可收合區塊或關閉控制', () => {
    const wrapper = mount(CulturalNotice, { props: { noticeCodes: NOTICE_CODES } });
    expect(wrapper.find('button, a, details, input, [role="button"]').exists()).toBe(false);
    expect(wrapper.text()).not.toMatch(/關閉|不再顯示|×/);
  });
});
