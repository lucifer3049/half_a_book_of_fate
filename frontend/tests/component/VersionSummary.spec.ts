/**
 * T118（VersionSummary）：版本摘要列出素材版本、八字與曆法規則版本，以及採用設定（FR-061；SC-015）。
 *
 * 資料來源：`bazi-18-1-default.json`（預設設定）與 `bazi-18-1-extended-tongzi.json`（神煞擴充集、
 * 童子煞開啟）的 `meta` 與 `calendar.settings_applied`。預期值：素材版本 2.11.0 與八字規則版本 1.6.0
 * 取自 FR-041；八字版本摘要代碼是後端 `test_rule_version.py` 手寫的正規化 JSON（預設設定）的 SHA-256，
 * 不抄 fixture；其餘是曆法規則版本 1.0.1、tzdb 2026f 與設定代碼的繁中名稱。
 * 神煞集合的名稱和對照選項第四題相同（T378；ui-content §12）。
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import VersionSummary from '../../src/components/bazi/VersionSummary.vue';

type BaziChartResponse = components['schemas']['BaziChartResponse'];

const CHARTS = import.meta.glob<BaziChartResponse>('../fixtures/bazi-*.json', {
  eager: true,
  import: 'default',
});
const DEFAULT = CHARTS['../fixtures/bazi-18-1-default.json']!;
const EXTENDED = CHARTS['../fixtures/bazi-18-1-extended-tongzi.json']!;
const CORE = CHARTS['../fixtures/bazi-us2-1-core-shensha.json']!;
const INCLUDED = CHARTS['../fixtures/bazi-us7-3-self-seat-include.json']!;

function mountSummary(response: BaziChartResponse) {
  return mount(VersionSummary, {
    props: { meta: response.meta, calendarSettings: response.calendar.settings_applied },
  });
}

function settingValue(wrapper: ReturnType<typeof mountSummary>, name: string): string {
  const term = wrapper.findAll('dt').find((dt) => dt.text() === name);
  expect(term, `應列出「${name}」`).toBeDefined();
  const value = term!.element.nextElementSibling;
  if (!value || value.tagName !== 'DD') throw new Error(`setting ${name} has no value`);
  return value.textContent?.trim() ?? '';
}

describe('VersionSummary（T118）', () => {
  it('列出素材版本、八字規則版本與曆法規則版本', () => {
    const wrapper = mountSummary(DEFAULT);
    expect(settingValue(wrapper, '素材版本')).toContain('2.11.0');
    expect(settingValue(wrapper, '八字規則版本')).toContain('1.6.0');
    expect(settingValue(wrapper, '曆法規則版本')).toContain('1.0.1');
    expect(wrapper.text()).toContain('2026f');
  });

  it('列出八字層 20 項採用設定（預設）', () => {
    const wrapper = mountSummary(DEFAULT);
    const expected: Record<string, string> = {
      土的長生: '火土同宮',
      '羊刃取法（神煞標籤）': '祿前一位',
      藏干順序: '軟體版（巳藏丙庚戊）',
      神煞落在本柱: '排除基準柱，另外標示',
      三合系神煞基準: '年支與日支',
      午未合化: '化土',
      起運折算法: '分鐘法',
      起運顯示: '精確實歲＋虛歲區間',
      神煞集合: '多列一些',
      學堂查法: '子平本',
      童子煞: '關閉',
      血刃查法: '年支版（《星學大成》卷三）',
      天德四仲月取法: '換支版',
      小運: '時柱的下一組為虛歲 1',
      伏吟範圍: '含原局伏吟',
      命宮身宮換月: '以中氣換月',
      胎元算法: '由月柱推算',
      生肖換年: '立春',
      辰未戌丑月: '整月土旺',
      司令: '徐樂吾日數表、實際經過時間、滿 30 日後仍是最後一干',
    };
    expect(Object.keys(expected)).toHaveLength(20);
    for (const [name, value] of Object.entries(expected)) {
      expect(settingValue(wrapper, name)).toBe(value);
    }
  });

  it('列出曆法層 5 項採用設定', () => {
    const wrapper = mountSummary(DEFAULT);
    expect(settingValue(wrapper, '年界')).toBe('立春換年');
    expect(settingValue(wrapper, '晚子時換日')).toBe('晚子時進一日');
    expect(settingValue(wrapper, '晚子時時干')).toBe('時干隨日柱日干');
    expect(settingValue(wrapper, '真太陽時')).toBe('不採用真太陽時');
    expect(settingValue(wrapper, '農曆曆表')).toBe('東八區農曆曆表');
  });

  it('依後端採用設定顯示，非預設設定也如實呈現（擴充集、童子煞開啟）', () => {
    const wrapper = mountSummary(EXTENDED);
    expect(settingValue(wrapper, '神煞集合')).toBe('多列一些');
    expect(settingValue(wrapper, '童子煞')).toBe('開啟');
    expect(settingValue(mountSummary(CORE), '神煞集合')).toBe('只列常用的');
    expect(settingValue(mountSummary(INCLUDED), '神煞落在本柱')).toBe('計入命中');
  });

  it('顯示八字與曆法的版本摘要代碼', () => {
    const text = mountSummary(DEFAULT).text();
    expect(text).toContain('c2876ffe63de308328f615b2e33b42f9755581ababddc74af8385ea938ddf583');
    expect(text).toContain('1.0.1|YB:LICHUN|LZ:ADVANCE|LZS:FOLLOW_DAY_PILLAR|TST:OFF|LT:UTC8');
  });
});
