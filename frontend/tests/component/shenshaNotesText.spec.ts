/**
 * T358（shenshaNotesText）：頁面的神煞說明與合約逐字相同（FR-092；SC-034；research R-47；
 * contracts/ui-content.md §11）。
 *
 * 文字的唯一來源是 `contracts/shensha-notes.json`。後端測試 `test_shensha_notes_redlines.py` 逐句檢查
 * 同一份檔案的紅線；這裡相同，頁面上的每一句就都檢查過。第二十四輪加入災煞，共 41 項（T369）。
 */
import { expect, it } from 'vitest';
import {
  SHENSHA_NOTES,
  SHENSHA_NOTES_INTRO,
  SHENSHA_NOTES_TITLE,
  SHENSHA_NOTE_HEADINGS,
} from '../../src/labels';
import contract from '../../../specs/002-bazi-chart/contracts/shensha-notes.json';

it('41 項說明的六段文字與契約檔逐字相同', () => {
  expect(Object.keys(contract.notes)).toHaveLength(41);
  expect(SHENSHA_NOTES).toEqual(contract.notes);
});

it('區塊標題、開頭與五個小標與契約檔逐字相同', () => {
  expect(SHENSHA_NOTES_TITLE).toBe(contract.title);
  expect(SHENSHA_NOTES_INTRO).toBe(contract.intro);
  expect(SHENSHA_NOTE_HEADINGS).toEqual(contract.headings);
});
