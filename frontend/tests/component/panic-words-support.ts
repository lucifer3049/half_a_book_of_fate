/**
 * 元件測試用的恐慌用語清單（T369）。唯一的一份在 `e2e/content-scan.spec.ts`，後端的
 * `test_shensha_notes_redlines.py` 也讀那一份；這裡以 `?raw` 讀成文字，不會匯入 Playwright。
 */
import contentScan from '../e2e/content-scan.spec.ts?raw';

const declaration = /const PANIC_WORDS = \[(.*?)\];/s.exec(contentScan);

export const PANIC_WORDS: readonly string[] = Array.from(
  (declaration?.[1] ?? '').matchAll(/'([^']+)'/g),
  (match) => match[1]!,
);

// 清單是空的時候，每個掃描都會空過。
if (PANIC_WORDS.length === 0) throw new Error('content-scan.spec.ts 裡找不到 PANIC_WORDS');
