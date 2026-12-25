/**
 * T272（司令）：FR-081；US10 #4、#6；contracts/ui-content.md §6。
 *
 * 預期值抄自 quickstart §5.7（1988-04-25：戊土；1988-04-13 亥時：乙木或癸水）與素材 §14.2 徐樂吾表：
 * 辰月乙 9、癸 3、戊 18；申月戊己 10、壬 3、庚 17。不由程式推算。
 */
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { beforeEach, describe, expect, it } from 'vitest';
import {
  COMMANDER_CHANGE,
  DAY_UNDETERMINED,
  DIGEST_CASE,
  expectText,
  mountCase,
  must,
  section,
  squash,
  type BaziChart,
  type ChartCase,
} from './us5-support';

const CURRENT = '[data-testid="commander-current"]';

let pinia: Pinia;

beforeEach(() => {
  pinia = createPinia();
  setActivePinia(pinia);
});

function commanderOf(testCase: ChartCase, edit?: (chart: BaziChart) => void) {
  return section(mountCase(testCase, pinia, edit).scope, 'month-commander-title');
}

/** 表格各段：天干、日數、是否寫「目前」。 */
function segmentsOf(testCase: ChartCase): string[][] {
  return commanderOf(testCase)
    .findAll('tbody tr')
    .map((row) => row.findAll('th, td').map((cell) => squash(cell.text())));
}

describe('MonthCommander（FR-081）', () => {
  it('精確時刻：寫出天干、五行與交節後的天數', () => {
    expect(squash(must(commanderOf(DIGEST_CASE), CURRENT).text())).toBe('戊土清明後滿20天');
  });

  it('不到一天寫「不滿 1 天」', () => {
    const commander = commanderOf(DIGEST_CASE, (chart) => {
      chart.month_commander!.elapsed_days = 0;
      chart.month_commander!.current = [0];
    });
    expect(squash(must(commander, CURRENT).text())).toBe('乙木清明後不滿1天');
  });

  it('只知時辰：不寫天數', () => {
    const commander = commanderOf(COMMANDER_CHANGE, (chart) => {
      chart.month_commander!.current = [0];
    });
    expect(squash(must(commander, CURRENT).text())).toBe('乙木');
  });

  it('可能的時間內換司令：兩個都列出', () => {
    expect(squash(must(commanderOf(COMMANDER_CHANGE), CURRENT).text())).toBe(
      '乙木或癸水可能的時間內換了司令',
    );
  });

  it('表格列出該月各段的天干與日數，目前的段以文字標出', () => {
    expect(segmentsOf(DIGEST_CASE)).toEqual([
      ['乙木', '9日', ''],
      ['癸水', '3日', ''],
      ['戊土', '18日', '目前'],
    ]);
    expect(segmentsOf(COMMANDER_CHANGE).map((row) => row[2])).toEqual(['目前', '目前', '']);
    const headers = commanderOf(DIGEST_CASE).findAll('thead th[scope="col"]');
    expect(headers.map((header) => header.text())).toEqual(['天干', '日數', '目前']);
  });

  it('申月第一段由戊、己同司', () => {
    expect(squash(must(commanderOf(DAY_UNDETERMINED), CURRENT).text())).toBe('戊己土');
    expect(segmentsOf(DAY_UNDETERMINED)[0]).toEqual(['戊己土', '10日', '目前']);
  });

  it('固定說明', () => {
    expectText(
      commanderOf(DIGEST_CASE),
      '古書把一個月分給幾個天干輪流當令。日數用現代常見的徐樂吾表，從節氣交接時刻起算，滿 30 日後仍算最後一個。',
    );
  });

  it('月柱無法判定：只寫原因', () => {
    const commander = commanderOf(DIGEST_CASE, (chart) => {
      chart.month_commander = null;
      chart.undetermined_fields.push({
        path: '/month_commander',
        reason: 'JIE_UNDETERMINED',
        upstream_code: 'HOUR_UNKNOWN',
      });
    });
    expectText(commander, '司令無法判定');
    expect(commander.findAll('table')).toHaveLength(0);
    expect(commander.text()).not.toContain('古書');
  });
});
