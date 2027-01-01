/** T384・FR-094、SC-036。期望值只依四柱與素材 §2.3、§4.1、§7.1，不取後端判定或產品對照表。 */
import { createPinia } from 'pinia';
import { expect, it } from 'vitest';
import {
  COMPLETE,
  DAY_UNDETERMINED,
  DIGEST_CASE,
  HOUR_UNKNOWN,
  CLOCK_CHANGE_DAY,
  fold,
  foldNotes,
  mountCase,
  squash,
  type BaziChart,
  type BaziChartResponse,
  type ChartCase,
  type Scope,
} from './us5-support';

function rows(scope: Scope) {
  const block = fold(scope, 'support');
  expect(block.text()).not.toMatch(/強|弱|得令|失令|得地|得勢|得助|總數|分數/);
  return block.findAll('.fold__body > dl > div').map((row) => squash(row.text()));
}

it('US10 #13：幫手與其餘天干分列，戊同時透干與藏支', () => {
  const { scope } = mountCase(DIGEST_CASE, createPinia());
  expect(rows(scope)).toEqual([
    '出生月份幫庚金辰月土旺，土生庚金',
    '地支的根1處日支戌藏辛（中氣）',
    '天干的幫手2個年干戊（偏印）時干己（正印）不是幫手：月干丙（七殺）',
    '地支裡的印星3處年支辰藏戊（偏印）月支辰藏戊（偏印）日支戌藏戊（偏印）',
  ]);
});
it('US10 #14：月份不幫，月支有根與印星。書本版只改氣位', () => {
  const regular = rows(mountCase(COMPLETE, createPinia()).scope);
  expect(regular).toEqual([
    '出生月份不幫庚金巳月火旺，火剋庚金',
    '地支的根2處月支巳藏庚（中氣）時支巳藏庚（中氣）',
    '天干的幫手3個年干庚（比肩）月干辛（劫財）時干辛（劫財）',
    '地支裡的印星4處年支午藏己（正印）月支巳藏戊（偏印）日支辰藏戊（偏印）時支巳藏戊（偏印）',
  ]);
  const book = mountCase({ ...COMPLETE, fixture: 'bazi-us7-4-hidden-stem-book' }, createPinia());
  expect(rows(book.scope)).toEqual(regular.map((text) => text.replaceAll('中氣', '餘氣')));
});
it('US10 #15：時辰不詳，缺柱說明在四項之前。專氣只寫本氣', () => {
  const { scope } = mountCase(HOUR_UNKNOWN, createPinia());
  expect(fold(scope, 'support').get('.fold__body').text()).toMatch(/^僅依已知的柱判定，未含時柱。/);
  expect(rows(scope)).toEqual([
    '出生月份幫丙火午月火旺，和丙火同屬火',
    '地支的根2處月支午藏丁（本氣）日支戌藏丁（餘氣）',
    '天干的幫手2個年干丙（比肩）月干甲（偏印）',
    '地支裡的印星已知的柱裡沒有',
  ]);
  expect(rows(mountCase(CLOCK_CHANGE_DAY, createPinia()).scope)[1]).toContain('月支卯藏乙（本氣）');
});
it('US10 #15：日主不明只寫原因', () => {
  const { scope } = mountCase(DAY_UNDETERMINED, createPinia());
  const block = fold(scope, 'support');
  expect(block.findAll('dl, .term-guide, .chart-note')).toHaveLength(0);
  expect(block.get('.fold__body').text()).toMatch(/無法判定.*夏令時間使日期不唯一/);
});
it('合成：月令不明不影響另外三項', () => {
  const { scope } = mountCase(COMPLETE, createPinia(), (chart) => {
    chart.seasonal_states = null;
    chart.undetermined_fields.push({
      path: '/seasonal_states',
      reason: 'JIE_UNDETERMINED',
      upstream_code: 'MINUTE_UNKNOWN',
    });
  });
  expect(foldNotes(scope, 'support')).toEqual(['部分無法判定']);
  expect(rows(scope)[0]).toMatch(/無法判定.*只知時辰/);
  expect(rows(scope).slice(1)).toEqual(rows(mountCase(COMPLETE, createPinia()).scope).slice(1));
});
it('合成：月柱缺失時列出其餘三柱的支撐，不列月支的根與印星', () => {
  const { scope } = mountCase(COMPLETE, createPinia(), (chart) => {
    chart.pillars.month = null;
    chart.seasonal_states = null;
    chart.undetermined_fields.push({
      path: '/seasonal_states',
      reason: 'JIE_UNDETERMINED',
      upstream_code: 'MINUTE_UNKNOWN',
    });
  });
  expect(foldNotes(scope, 'support')).toEqual(['部分無法判定']);
  expect(rows(scope)).toEqual([
    '出生月份無法判定（只知時辰）',
    '地支的根1處時支巳藏庚（中氣）',
    '天干的幫手2個年干庚（比肩）時干辛（劫財）',
    '地支裡的印星3處年支午藏己（正印）日支辰藏戊（偏印）時支巳藏戊（偏印）',
  ]);
});
it.each([COMPLETE, HOUR_UNKNOWN])(
  '$title：只讀後端給的根和十神，零筆仍列出不是幫手的天干',
  (testCase) => {
    const { scope } = mountCase(testCase, createPinia(), (chart) => {
      chart.day_master_roots!.roots = [];
      for (const pillar of Object.values(chart.pillars)) {
        if (!pillar) continue;
        if (pillar.position !== 'day') pillar.stem_ten_god = 'qisha';
        for (const hidden of pillar.hidden_stems) hidden.ten_god = 'shishen';
      }
    });
    const empty = testCase === COMPLETE ? '沒有' : '已知的柱裡沒有';
    const result = rows(scope);
    expect(result[1]).toBe('地支的根' + empty);
    expect(result[2]).toContain('天干的幫手' + empty + '不是幫手：年干');
    expect(result[3]).toBe('地支裡的印星' + empty);
  },
);

// US10 #13～#15 已逐字核對相、死、旺，另外兩種同樣要標清楚日主。
it.each([
  ['bazi-us8-2-near-zhongqi', '出生月份不幫丁火辰月土旺，丁火生土'],
  ['bazi-us10-6-zhongqi-in-window', '出生月份不幫乙木辰月土旺，乙木剋土'],
])('休、囚的關係句：%s', (fixture, expected) => {
  const { scope } = mountCase({ ...COMPLETE, fixture }, createPinia());
  expect(rows(scope)[0]).toBe(expected);
});

const stems = '甲乙丙丁戊己庚辛壬癸';
const branches = '子丑寅卯辰巳午未申酉戌亥';
const hiddenStems = [
  '癸',
  '己癸辛',
  '甲丙戊',
  '乙',
  '戊乙癸',
  '丙庚戊',
  '丁己',
  '己丁乙',
  '庚壬戊',
  '辛',
  '戊辛丁',
  '壬甲',
];
const gods = [
  ['比肩', '劫財'],
  ['食神', '傷官'],
  ['偏財', '正財'],
  ['七殺', '正官'],
  ['偏印', '正印'],
] as const;
const element = '木火土金水';
const monthElements = '水土木木土火火土金金土水';

function reference(chart: BaziChart, book: boolean) {
  const { year, month, day, hour } = chart.pillars;
  if (!day || !month) return [];
  const master = day.ganzhi.stem;
  const dm = Math.floor(master / 2);
  const name = stems[master]! + element[dm];
  const m = monthElements[month.ganzhi.branch]!;
  const relation = (element.indexOf(m) - dm + 5) % 5;
  const phrase = [
    '和' + name + '同屬' + m,
    name + '生' + m,
    name + '剋' + m,
    m + '剋' + name,
    m + '生' + name,
  ][relation];
  const result = relation === 0 || relation === 4 ? '幫' : '不幫';
  const god = (stem: number) => gods[(Math.floor(stem / 2) - dm + 5) % 5]![(stem + master) % 2]!;
  const roots: string[] = [],
    helpers: string[] = [],
    others: string[] = [],
    resources: string[] = [];
  for (const [i, pillar] of [year, month, day, hour].entries()) {
    if (!pillar) continue;
    const { stem, branch } = pillar.ganzhi;
    const pos = '年月日時'[i]!;
    if (i !== 2) {
      const role = god(stem);
      const list = ['比肩', '劫財', '偏印', '正印'].includes(role) ? helpers : others;
      list.push(pos + '干' + stems[stem] + '（' + role + '）');
    }
    const hidden = book && branch === 5 ? '丙戊庚' : hiddenStems[branch]!;
    for (const [j, char] of [...hidden].entries()) {
      const role = god(stems.indexOf(char));
      const line = pos + '支' + branches[branch] + '藏' + char;
      if (role === '比肩' || role === '劫財') roots.push(line + '（' + '本中餘'[j] + '氣）');
      if (role === '正印' || role === '偏印') resources.push(line + '（' + role + '）');
    }
  }
  const count = (list: string[], unit = '處') =>
    list.length ? list.length + unit + list.join('') : year && hour ? '沒有' : '已知的柱裡沒有';
  return [
    '出生月份' + result + name + branches[month.ganzhi.branch] + '月' + m + '旺，' + phrase,
    '地支的根' + count(roots),
    '天干的幫手' + count(helpers, '個') + (others.length ? '不是幫手：' + others.join('、') : ''),
    '地支裡的印星' + count(resources),
  ];
}

const fixtures = import.meta.glob<BaziChartResponse>('../fixtures/bazi-*.json', {
  eager: true,
  import: 'default',
});
const cases = Object.entries(fixtures).flatMap(([path, response]) => {
  const fixture = path.split('/').pop()!.replace('.json', '');
  return (response.candidates?.map((c) => c.condition) ?? [null]).map(
    (condition) =>
      ({
        fixture,
        condition,
        title: fixture + ' ' + (condition ?? ''),
        book: response.meta.settings_applied.hidden_stem_order === 'book',
      }) satisfies ChartCase & { book: boolean },
  );
});
it.each(cases)('SC-036：$title 四項符合獨立查表', (testCase) => {
  const { chart, scope } = mountCase(testCase, createPinia());
  expect(rows(scope)).toEqual(reference(chart, testCase.book));
});
