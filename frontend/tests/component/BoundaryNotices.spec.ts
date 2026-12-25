/**
 * T118（BoundaryNotices）：邊界旗標與限制說明（FR-061；SC-015；data-model §2.26.2）。
 *
 * - 每個邊界旗標以繁體中文名稱與說明呈現，並列出後端 `bazi_affected_fields` 的受影響欄位。
 * - 前端只渲染後端清單，不自行推算依賴：子欄位 pointer 不寫成整柱改變；陣列級 `/dayun/steps`、
 *   `/liunian` 表示「部分項目可能受影響」；詞彙外 pointer 顯示通用標籤、不回顯原字串。
 *
 * 資料來源：`bazi-18-1-default.json`（NEAR_SHICHEN_BOUNDARY，13 項受影響欄位）、
 * `bazi-late-zi-2024-02-10.json`（NEAR_SHICHEN_BOUNDARY 與 LATE_ZI_HOUR，各 26 項，含子欄位 pointer）、
 * `bazi-us6-17-undetermined-main.json`（無旗標）；限制說明以契約 `Limitation` 手寫合成資料。
 * 標籤字面值抄自 `src/labels` 的 46 項 pointer 對照（data-model §2.26.2）。
 * T212（FR-005）：時柱改變時命宮與身宮跟著改變；日柱改變時另有胎息。
 * T272（FR-005、FR-082）：小運由時柱推算，時柱改變時跟著改變。
 * T221a（FR-061、FR-074；contracts/ui-simplified-page.md §3）：名稱與說明直接顯示，受影響欄位收在
 * 該旗標的 `<details>`，預設收合；清單的斷言一律在收合區內讀取。
 */
import { mount, type DOMWrapper } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import BoundaryNotices from '../../src/components/bazi/BoundaryNotices.vue';
import { must, squash } from './us5-support';

type BaziChartResponse = components['schemas']['BaziChartResponse'];
type BoundaryFlag = components['schemas']['BoundaryFlag'];
type BoundaryFlagExtension = components['schemas']['BoundaryFlagExtension'];
type Limitation = components['schemas']['Limitation'];

const CHARTS = import.meta.glob<BaziChartResponse>('../fixtures/bazi-*.json', {
  eager: true,
  import: 'default',
});

function load(name: string): BaziChartResponse {
  const response = CHARTS[`../fixtures/${name}.json`];
  if (!response?.chart) throw new Error(`fixture ${name} has no chart`);
  return response;
}

function mountNotices(
  flags: readonly BoundaryFlag[],
  extensions: readonly BoundaryFlagExtension[],
  limitations: readonly Limitation[] = [],
) {
  return mount(BoundaryNotices, { props: { flags, extensions, limitations } });
}

function mountFixture(name: string) {
  const response = load(name);
  return mountNotices(
    response.calendar.boundary_flags,
    response.chart!.boundary_flag_extensions,
    response.calendar.limitations,
  );
}

function affectedLabels(wrapper: ReturnType<typeof mountNotices>, code: string): string[] {
  const details = must(wrapper, `[data-flag="${code}"] details`);
  return details.findAll('[data-testid="affected-field"]').map((li) => li.text());
}

/** 看得到的文字：不含只給螢幕閱讀器的部分。 */
function visibleText(target: DOMWrapper<Element>): string {
  const copy = target.element.cloneNode(true) as Element;
  for (const hidden of copy.querySelectorAll('.sr-only')) hidden.remove();
  return squash(copy.textContent ?? '');
}

const SHICHEN_FIELDS_18_1 = [
  '時柱（整柱）',
  '日主通根',
  '十神計數',
  '五行分佈',
  '空亡',
  '干支關係',
  '原局伏吟',
  '神煞',
  '格局名稱與候選',
  '大運各步（部分項目可能受影響）',
  '流年（部分項目可能受影響）',
  '命宮與身宮',
  '小運',
];

const LATE_ZI_FIELDS = [
  '年干的十神',
  '年支藏干及其十神',
  '年柱的長生',
  '年柱長生的依據',
  '年柱是否落空亡（日旬）',
  '月干的十神',
  '月支藏干及其十神',
  '月柱的長生',
  '月柱長生的依據',
  '月柱是否落空亡（日旬）',
  '日柱（整柱）',
  '時柱（整柱）',
  '日主',
  '日主通根',
  '十神計數',
  '五行分佈',
  '空亡',
  '干支關係',
  '原局伏吟',
  '神煞',
  '格局名稱與候選',
  '大運各步（部分項目可能受影響）',
  '流年（部分項目可能受影響）',
  '胎息',
  '命宮與身宮',
  '小運',
];

describe('BoundaryNotices（T118）', () => {
  it('§18.1：接近時辰交界以繁中名稱與說明呈現，並依後端次序列出 13 項受影響欄位', () => {
    const wrapper = mountFixture('bazi-18-1-default');
    const flag = wrapper.find('[data-flag="NEAR_SHICHEN_BOUNDARY"]');
    expect(flag.text()).toContain('接近時辰交界');
    // 契約只定義名稱；說明文字依 QA16-007 的裁決。
    expect(must(flag, 'p').text()).toBe(
      '排盤用的時間靠近兩個時辰的交界。如果確定出生時間沒有記錯，就不用理會；如果只記得大概，時柱可能不同，午夜前後出生的話，日柱也可能不同。',
    );
    expect(affectedLabels(wrapper, 'NEAR_SHICHEN_BOUNDARY')).toEqual(SHICHEN_FIELDS_18_1);
  });

  it('晚子時合成盤：兩個旗標各自列出後端清單；子欄位 pointer 不寫成整柱改變', () => {
    const wrapper = mountFixture('bazi-late-zi-2024-02-10');
    expect(wrapper.find('[data-flag="LATE_ZI_HOUR"]').text()).toContain('晚子時');
    expect(wrapper.find('[data-flag="LATE_ZI_HOUR"]').text()).toContain(
      '出生於 23:00 至 24:00 的晚子時，日柱與時柱依晚子時設定而定。',
    );
    for (const code of ['NEAR_SHICHEN_BOUNDARY', 'LATE_ZI_HOUR']) {
      const labels = affectedLabels(wrapper, code);
      expect(labels).toEqual(LATE_ZI_FIELDS);
      expect(labels).not.toContain('年柱（整柱）');
      expect(labels).not.toContain('月柱（整柱）');
    }
  });

  it('名稱與說明直接顯示；受影響欄位收在「哪些內容可能不同」，預設收合（T221a）', () => {
    const wrapper = mountFixture('bazi-18-1-default');
    const flag = must(wrapper, '[data-flag="NEAR_SHICHEN_BOUNDARY"]');
    const details = must(flag, 'details');
    expect((details.element as HTMLDetailsElement).open).toBe(false);
    expect(visibleText(must(details, 'summary'))).toBe('哪些內容可能不同');
    expect(must(flag, 'strong').element.closest('details')).toBeNull();
    expect(must(flag, 'p').element.closest('details')).toBeNull();
    expect(flag.findAll('[data-testid="affected-field"]')).toHaveLength(SHICHEN_FIELDS_18_1.length);
    expect(wrapper.text()).not.toContain('受影響的命盤欄位');
  });

  it('有兩個旗標時，螢幕閱讀器聽得出收合區屬於哪一個；名稱以看得到的文字開頭（T221a）', () => {
    const wrapper = mountFixture('bazi-late-zi-2024-02-10');
    const summaries = wrapper.findAll('summary');
    expect(summaries.map((summary) => squash(summary.text()))).toEqual([
      '哪些內容可能不同：接近時辰交界',
      '哪些內容可能不同：晚子時',
    ]);
    expect(summaries.map(visibleText)).toEqual(['哪些內容可能不同', '哪些內容可能不同']);
  });

  it('沒有受影響欄位的旗標與限制說明不渲染收合區（T221a）', () => {
    const wrapper = mountNotices(
      [],
      [{ code: 'DST_IN_EFFECT', bazi_affected_fields: [] }],
      [{ code: 'HOUR_UNKNOWN', affected_fields: ['hour_pillar'] }],
    );
    expect(wrapper.findAll('[data-flag], [data-limitation]')).toHaveLength(2);
    expect(wrapper.find('details').exists()).toBe(false);
  });

  it('只渲染後端清單、不自行推算依賴：單一子欄位 pointer 只顯示該欄位', () => {
    const wrapper = mountNotices(
      [
        {
          code: 'NEAR_SHICHEN_BOUNDARY',
          affected_fields: ['shichen', 'hour_pillar'],
          distance_minutes: 5,
          reference_instant_utc: '2000-01-01T03:00:00Z',
          related_setting: null,
          note_code: null,
        },
      ],
      [{ code: 'NEAR_SHICHEN_BOUNDARY', bazi_affected_fields: ['/pillars/hour/stem_ten_god'] }],
    );
    expect(affectedLabels(wrapper, 'NEAR_SHICHEN_BOUNDARY')).toEqual(['時干的十神']);
    expect(wrapper.text()).not.toContain('時柱（整柱）');
  });

  it('詞彙外 pointer 顯示通用標籤，不回顯原字串', () => {
    const wrapper = mountNotices(
      [
        {
          code: 'DST_IN_EFFECT',
          affected_fields: [],
          distance_minutes: null,
          reference_instant_utc: null,
          related_setting: null,
          note_code: null,
        },
      ],
      [{ code: 'DST_IN_EFFECT', bazi_affected_fields: ['/not/a/known/pointer'] }],
    );
    expect(affectedLabels(wrapper, 'DST_IN_EFFECT')).toEqual(['其他命盤欄位']);
    expect(wrapper.text()).not.toContain('/not/a/known/pointer');
  });

  it('限制說明以繁中名稱與說明呈現', () => {
    const wrapper = mountNotices(
      [],
      [],
      [{ code: 'HOUR_UNKNOWN', affected_fields: ['hour_pillar'] }],
    );
    const item = wrapper.find('[data-limitation="HOUR_UNKNOWN"]');
    expect(item.text()).toContain('時辰不詳');
    expect(item.text()).toContain('不知出生時辰，時柱與依賴時柱的欄位無法判定。');
  });

  it('沒有旗標與限制時不顯示任何提示項目', () => {
    const wrapper = mountFixture('bazi-us6-17-undetermined-main');
    expect(wrapper.findAll('[data-flag]')).toHaveLength(0);
    expect(wrapper.findAll('[data-limitation]')).toHaveLength(0);
  });

  it('不顯示 pointer 原字串（只顯示繁中標籤）', () => {
    const text = mountFixture('bazi-late-zi-2024-02-10').text();
    expect(text).not.toContain('/pillars');
    expect(text).not.toContain('/liunian');
  });
});
