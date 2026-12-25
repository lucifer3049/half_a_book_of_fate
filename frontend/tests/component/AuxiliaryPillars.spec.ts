/**
 * T209（AuxiliaryPillars）：胎元、胎息、命宮、身宮的呈現（FR-073、FR-075；US8 #4～#6；
 * contracts/ui-simplified-page.md §5）。
 *
 * 以 ChartView 掛載後端匯出的 fixture。預期值：
 * - 1988-04-25 06:30（素材 §19.0 P1）：胎元丁未天河水、胎息乙卯大溪水、命宮辛酉石榴木、
 *   身宮今法辛酉石榴木、古法乙卯大溪水。
 * - 1996-04-20（穀雨 03:10，`zhongqi_1996_guyu_shouxing.csv` 19:10Z）：交接前命宮己亥、今法乙未、
 *   古法癸巳，交接後戊戌、丙申、壬辰（素材 §19 手推）；納音依六十甲子納音表。03:05 距交接 5 分鐘。
 * - 時辰不詳（丙子 甲午 丙戌）：胎元為甲午天干進一、地支進三得乙酉泉中水；胎息為丙戌的天干五合
 *   與地支六合得辛卯松柏木。
 * 說明文字抄自契約 §5。
 */
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { beforeEach, describe, expect, it } from 'vitest';
import {
  DAY_UNDETERMINED,
  HOUR_UNKNOWN,
  expectNoText,
  expectText,
  loadFixture,
  mountCase,
  mountChart,
  must,
  squash,
  type Scope,
} from './us5-support';

const P1 = 'bazi-us8-1-auxiliary-p1';
const NEAR = 'bazi-us8-2-near-zhongqi';
const IN_WINDOW = 'bazi-us8-4-zhongqi-in-window';

const DESCRIPTIONS = {
  tai_yuan: '推算的受胎月份。傳統用來象徵出生前的根基，不是實際的受孕日期。',
  tai_xi: '和日柱相合的一組干支。傳統當作胎元的補充，後來較少使用。',
  ming_gong: '由出生月份和時辰定位。傳統用來看主要性向和人生重心。',
  shen_gong: '和命宮搭配來看。傳統用來看後天的作為。',
} as const;
type Item = keyof typeof DESCRIPTIONS;

let pinia: Pinia;

beforeEach(() => {
  pinia = createPinia();
  setActivePinia(pinia);
});

function auxiliary(fixture: string) {
  return must(mountChart(loadFixture(fixture), pinia), '[data-testid="auxiliary-pillars"]');
}

function item(scope: Scope, name: Item) {
  return must(scope, `[data-auxiliary="${name}"]`);
}

describe('四項干支、納音與固定說明（T209；FR-075；US8 #4、#6）', () => {
  it('P1：四項的干支與納音', () => {
    const block = auxiliary(P1);
    expectText(item(block, 'tai_yuan'), '胎元');
    expectText(item(block, 'tai_yuan'), '丁未');
    expectText(item(block, 'tai_yuan'), '天河水');
    expectText(item(block, 'tai_xi'), '胎息');
    expectText(item(block, 'tai_xi'), '乙卯');
    expectText(item(block, 'tai_xi'), '大溪水');
    expectText(item(block, 'ming_gong'), '命宮');
    expectText(item(block, 'ming_gong'), '辛酉');
    expectText(item(block, 'ming_gong'), '石榴木');
  });

  it('身宮並列今法與古法，樣式類別相同', () => {
    const shenGong = item(auxiliary(P1), 'shen_gong');
    const modern = must(shenGong, '[data-method="modern"]');
    const classical = must(shenGong, '[data-method="classical"]');
    expect(squash(modern.text())).toBe('今法辛酉石榴木');
    expect(squash(classical.text())).toBe('古法乙卯大溪水');
    expect(classical.classes()).toEqual(modern.classes());
    const classesInside = (scope: Scope) =>
      scope.findAll('*').map((element) => element.classes().join(' '));
    expect(classesInside(classical)).toEqual(classesInside(modern));
  });

  it.each([P1, NEAR, 'bazi-18-1-default'])('%s：說明文字固定，不隨命盤改變', (fixture) => {
    const block = auxiliary(fixture);
    for (const [name, text] of Object.entries(DESCRIPTIONS)) {
      expectText(item(block, name as Item), text);
    }
  });

  it('「和其他網站不一樣？」寫明換月與身宮兩種算法', () => {
    const details = must(auxiliary(P1), 'details');
    expect(must(details, 'summary').text()).toBe('和其他網站不一樣？');
    expect((details.element as HTMLDetailsElement).open).toBe(false);
    expectText(
      details,
      '這裡的命宮和身宮以「中氣」換月，例如穀雨、小滿；有些網站以「節」換月，例如清明、立夏，所以同一個生日可能得到不同結果。',
    );
    expectText(
      details,
      '身宮有兩種算法。今法是現在多數網站的做法，還沒有找到古籍原文。古法出自《淵海子平》，書中沒有說明何時換月，這裡沿用命宮的做法。',
    );
  });

  it.each([P1, NEAR, IN_WINDOW, HOUR_UNKNOWN.fixture])(
    '%s：不比較準不準，不用來推斷健康、懷孕、壽命',
    (fixture) => {
      const block = auxiliary(fixture);
      expectText(block, '胎元');
      const text = squash(block.text()).replaceAll('不是實際的受孕日期', '');
      for (const word of ['較準', '更準', '懷孕', '受孕', '健康', '壽命', '吉', '凶']) {
        expect(text).not.toContain(word);
      }
    },
  );
});

describe('接近中氣、時段內有中氣與不可判定（T209；FR-073；US8 #5）', () => {
  it('接近中氣：直接寫出差幾分鐘，不收在說明裡', () => {
    const notice = must(auxiliary(NEAR), '[data-testid="near-zhongqi"]');
    expect(squash(notice.text())).toBe(
      squash('出生時間和穀雨交接只差 5 分鐘。如果時間差了幾分鐘，命宮和身宮可能不同。'),
    );
    expect(notice.element.closest('details')?.dataset.section).toBe('auxiliary');
  });

  it('相差 0 分鐘：寫成正好在交接的那一分鐘（QA16-008，合成）', () => {
    const { scope } = mountCase({ title: '', fixture: NEAR, condition: null }, pinia, (chart) => {
      chart.auxiliary_pillars.palaces!.basis.zhongqi_distance_minutes = 0;
    });
    expect(squash(must(scope, '[data-testid="near-zhongqi"]').text())).toBe(
      '出生時間正好在穀雨交接的那一分鐘。如果時間差了幾分鐘，命宮和身宮可能不同。',
    );
  });

  it('不接近中氣時沒有這一句', () => {
    const block = auxiliary(P1);
    expectText(block, '辛酉');
    expect(block.findAll('[data-testid="near-zhongqi"]')).toHaveLength(0);
  });

  it('時段內有中氣：交接前後兩組並列，樣式相同，不預選', () => {
    const block = auxiliary(IN_WINDOW);
    expectText(block, '這個時辰內遇到穀雨交接（1996-04-20 03:10）');
    const before = must(block, '[data-transition="before"]');
    const after = must(block, '[data-transition="after"]');
    for (const text of ['交接前', '己亥', '平地木', '乙未', '沙中金', '癸巳', '長流水']) {
      expectText(before, text);
    }
    for (const text of ['交接後', '戊戌', '平地木', '丙申', '山下火', '壬辰', '長流水']) {
      expectText(after, text);
    }
    expect(after.classes()).toEqual(before.classes());
    expect(
      block.findAll('input, [aria-selected], [aria-current], [aria-pressed], [hidden]'),
    ).toHaveLength(0);
    // 胎元、胎息不受中氣影響：壬辰月、丁亥日（手推）。
    expectText(item(block, 'tai_yuan'), '癸未');
    expectText(item(block, 'tai_xi'), '壬寅');
  });

  it('時辰不詳：命宮與身宮寫原因，胎元、胎息照常', () => {
    const block = auxiliary(HOUR_UNKNOWN.fixture);
    expectText(item(block, 'tai_yuan'), '乙酉');
    expectText(item(block, 'tai_yuan'), '泉中水');
    expectText(item(block, 'tai_xi'), '辛卯');
    expectText(item(block, 'tai_xi'), '松柏木');
    const reason = must(block, '[data-undetermined="/auxiliary_pillars/palaces"]');
    expect(squash(reason.text())).toBe('命宮與身宮無法判定（時辰不詳）');
    expect(reason.element.closest('details')?.dataset.section).toBe('auxiliary');
  });

  it('日柱不明：胎息寫原因', () => {
    const block = auxiliary(DAY_UNDETERMINED.fixture);
    const reason = must(block, '[data-undetermined="/auxiliary_pillars/tai_xi"]');
    expect(squash(reason.text())).toBe('胎息無法判定（夏令時間使日期不唯一）');
    expectNoText(item(block, 'tai_yuan'), '無法判定');
  });
});
