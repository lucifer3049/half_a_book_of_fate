/**
 * T119：SC-015 需求對照表完整性（SC-015「覆蓋率 100%（以需求對照表核對）」；R-18）。
 *
 * - SC-015 列舉的每個區塊與互動都至少對應一列。
 * - 每一列指向的測試檔都存在，且沒有「待補」殘留。
 *
 * 「沒有待補」與待補列的檔案存在檢查要到 US7 結束（T164）才全綠；Phase 7（US4）
 * 期間的紅燈依設計存在，須如實記錄（tasks T119、T134）。
 */
import { describe, expect, it } from 'vitest';
import { REQUIREMENTS_MAP } from '../requirements-map';

// spec SC-015 原文列舉的項目（依原文順序），其後四項是第十六輪的新區塊（tasks T213），最後四項是第十八輪的（T273）。
const SC015_ITEMS = [
  '表單',
  '四柱表',
  '五行分佈',
  '十神計數',
  '關係',
  '神煞與自坐旗標',
  '格局與候選',
  '大運 10 步與選擇',
  '流年檢視',
  '部分命盤',
  '候選命盤',
  '每個邊界旗標與限制說明',
  '版本摘要',
  '兩種年界說明與採用年柱',
  '傳統文化提示',
  '17 個錯誤碼的錯誤顯示',
  '輔助干支',
  '出生地',
  '真太陽時對照',
  '進階資料',
  '摘要卡',
  '收合與全部展開',
  '旺相休囚死與司令',
  '大運的十個流年與小運',
] as const;

const EXISTING_TESTS = new Set(
  Object.keys(import.meta.glob('./*.spec.ts')).map((path) =>
    path.replace(/^\.\//, 'tests/component/'),
  ),
);

describe('SC-015 需求對照表', () => {
  it('SC-015 列舉的每一項都有對應列', () => {
    const covered = new Set(REQUIREMENTS_MAP.map((row) => row.sc015));
    for (const item of SC015_ITEMS) {
      expect(covered.has(item), item).toBe(true);
    }
  });

  it('列識別碼不重複，每列至少一個元件測試檔', () => {
    const ids = REQUIREMENTS_MAP.map((row) => row.id);
    expect(new Set(ids).size).toBe(ids.length);
    for (const row of REQUIREMENTS_MAP) {
      expect(row.tests.length, row.id).toBeGreaterThan(0);
      for (const test of row.tests) {
        expect(test, row.id).toMatch(/^tests\/component\/[A-Za-z-]+\.spec\.ts$/);
      }
    }
  });

  it('待補列都標明由 US5 或 US7 補上', () => {
    for (const row of REQUIREMENTS_MAP) {
      if (row.status === '待補') {
        expect(['US5', 'US7'], row.id).toContain(row.pendingStory);
      } else {
        expect(row.pendingStory, row.id).toBeUndefined();
      }
    }
  });

  it('每一列指向的測試檔都存在', () => {
    const missing = REQUIREMENTS_MAP.flatMap((row) =>
      row.tests.filter((test) => !EXISTING_TESTS.has(test)).map((test) => `${row.id}: ${test}`),
    );
    expect(missing).toEqual([]);
  });

  it('第十九輪的需求都有對應列（T298）', () => {
    for (const requirement of ['FR-085', 'FR-086', 'FR-087']) {
      const rows = REQUIREMENTS_MAP.filter((row) => row.item.includes(requirement));
      expect(rows, requirement).not.toHaveLength(0);
    }
  });

  it('第二十輪的需求都有對應列（T324）', () => {
    for (const requirement of ['FR-089', 'FR-090', 'FR-091']) {
      const rows = REQUIREMENTS_MAP.filter((row) => row.item.includes(requirement));
      expect(rows, requirement).not.toHaveLength(0);
    }
  });

  it('第二十三輪的需求有對應列（T359）', () => {
    const rows = REQUIREMENTS_MAP.filter((row) => row.item.includes('FR-092'));
    expect(rows).not.toHaveLength(0);
  });

  it('第二十四輪的需求有對應列（T369）', () => {
    const rows = REQUIREMENTS_MAP.filter((row) => row.item.includes('FR-093'));
    expect(rows).not.toHaveLength(0);
  });

  it('第二十六輪的需求有對應列（T384）', () => {
    expect(REQUIREMENTS_MAP.some((row) => row.item.includes('FR-094'))).toBe(true);
  });
  it('沒有「待補」殘留（US7 結束時才全綠）', () => {
    const pending = REQUIREMENTS_MAP.filter((row) => row.status === '待補').map(
      (row) => `${row.id}（${row.pendingStory ?? '?'}）`,
    );
    expect(pending).toEqual([]);
  });
});
