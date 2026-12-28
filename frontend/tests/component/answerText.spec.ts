/** 句子裡的名稱（003 tasks T060；FR-003、FR-034）：AI 剛說過的詞不再說一次，意思不變。 */
import { describe, expect, it } from 'vitest';
import { paragraphsOf } from '../../src/components/explain/answerText';
import facts from '../fixtures/explain/facts.json';
import { conclusion, inYear, ofCandidate } from '../fixtures/explain/findings';
import type { Fact } from './explain-support';

const FACTS = facts.facts as unknown as Fact[];

function sample(id: string): Fact {
  const found = FACTS.find((item) => item.id === id);
  if (!found) throw new Error(`fixture 沒有 ${id}`);
  return found;
}

const MASTER = sample('pillar.day.stem');
const YEAR = sample('liunian.current');
const STEP = sample('dayun.current');
const WORK = conclusion('work.style.none');
const BEFORE = ofCandidate('before', WORK);
const AFTER = ofCandidate('after', WORK);
const ROBBED = inYear(2026, 'money.peer_rob');

/** 文字與依據依次接成一段。 */
function sentence(...pieces: readonly (string | Fact)[]): string {
  const basis = pieces.filter((piece) => typeof piece !== 'string');
  const parts = pieces.map((piece) =>
    typeof piece === 'string'
      ? { type: 'text' as const, text: piece }
      : { type: 'fact' as const, id: piece.id },
  );
  const section = { parts, basis, added_signals: [], health: [] };
  return paragraphsOf([section]).join('\n');
}

describe('AI 剛說過的詞', () => {
  it.each<readonly [string, string, Fact, string]>([
    ['今年', '今年是', YEAR, '今年是丙午（七殺）'],
    ['今年的主題', '今年的主題看', YEAR, '今年的主題看丙午（七殺）'],
    ['大運', '目前的大運是', STEP, '目前的大運是甲申（偏財）'],
    ['日主', '代表你本人的日主是', MASTER, '代表你本人的日主是庚金'],
    ['日主，也就是', '代表你本人的日主，也就是', MASTER, '代表你本人的日主，也就是庚金'],
    ['哪一張', '交接前看', BEFORE, '交接前看「做事傾向不明顯」'],
    ['哪一張的', '交接後的', AFTER, '交接後的「做事傾向不明顯」'],
    ['AI 說的換節', '換節後的這張，', AFTER, '交接後的這張，「做事傾向不明顯」'],
    [
      '兩張分開說',
      '交接前是日主庚金，交接後是',
      ofCandidate('after', MASTER),
      '交接前是日主庚金，交接後是日主庚金',
    ],
    ['哪一張與日主', '日主在交接前是', ofCandidate('before', MASTER), '日主在交接前是日主庚金'],
  ])('%s：不再說一次', (_, before, fact, expected) => {
    expect(sentence(before, fact, '，表示')).toBe(`${expected}，表示`);
  });

  it('年份放進括號，留在畫面上可以核對', () => {
    expect(sentence('今年的', ROBBED, '偏不利')).toBe('今年（2026 年）的「比劫奪財」偏不利');
    expect(sentence('同一年的', ROBBED, '偏不利')).toBe('同一年（2026 年）的「比劫奪財」偏不利');
  });
});

describe('不是同一件事，或已經隔開的，名稱保持完整', () => {
  it.each<readonly [string, string, Fact, string]>([
    ['段落開頭', '', YEAR, '今年丙午（七殺）'],
    ['另一年', '明年不像', YEAR, '明年不像今年丙午（七殺）'],
    ['兩年一起說', '今年和明年不同，', YEAR, '今年和明年不同，今年丙午（七殺）'],
    ['另一張', '交接前不明顯，', AFTER, '交接前不明顯，交接後的「做事傾向不明顯」'],
    ['兩張一起說', '交接前和交接後的', BEFORE, '交接前和交接後的交接前的「做事傾向不明顯」'],
    ['前一句', '今年要小心。', YEAR, '今年要小心。今年丙午（七殺）'],
    ['前一段', '先看今年\n', YEAR, '先看今年\n今年丙午（七殺）'],
    ['隔得遠', '今年工作上比較容易有變動，', YEAR, '今年工作上比較容易有變動，今年丙午（七殺）'],
    ['只說大運', '現在的大運走到', STEP, '現在的大運走到目前的大運甲申（偏財）'],
    ['年份不接在「年的」後面', '今年有', ROBBED, '今年有2026 年的「比劫奪財」'],
    ['兩年的依據', '今年和明年的', ROBBED, '今年和明年的2026 年的「比劫奪財」'],
    ['兩年，換個連接詞', '今年以及明年的', ROBBED, '今年以及明年的2026 年的「比劫奪財」'],
    ['兩年，再換一個', '今年還有明年的', ROBBED, '今年還有明年的2026 年的「比劫奪財」'],
    ['兩年的主題，換連接詞', '明年以及今年的主題是', YEAR, '明年以及今年的主題是今年丙午（七殺）'],
    ['一段年份', '這十年的', ROBBED, '這十年的2026 年的「比劫奪財」'],
    ['兩年的主題', '明年與今年的主題，', YEAR, '明年與今年的主題，今年丙午（七殺）'],
    ['兩張都有', '交接前與交接後都有', AFTER, '交接前與交接後都有交接後的「做事傾向不明顯」'],
    ['別人的日主', '伴侶的日主和', MASTER, '伴侶的日主和日主庚金'],
    ['對方的日主', '對方的日主是', MASTER, '對方的日主是日主庚金'],
  ])('%s', (_, before, fact, expected) => {
    expect(sentence(before, fact, '，表示')).toBe(`${expected}，表示`);
  });

  it('兩年各自引用時，各自放進括號', () => {
    const next = inYear(2027, 'money.peer_rob');
    expect(sentence('今年的', ROBBED, '與明年的', next, '都偏不利')).toBe(
      '今年（2026 年）的「比劫奪財」與明年（2027 年）的「比劫奪財」都偏不利',
    );
  });

  it('「換節」是別的詞的一部分時不改', () => {
    const text = '換節能家電、換節約能源的燈、生在換節氣的時刻、交換節慶禮物、轉換節點、工作換節奏';
    expect(sentence(text)).toBe(text);
  });

  it('今年與日柱的關係：去掉「今年」就讀不通', () => {
    const relation = FACTS.find(({ id }) => id.startsWith('liunian.current.relation.'));
    if (!relation) throw new Error('fixture 沒有流年的關係');
    expect(sentence('今年的', relation)).toMatch(/^今年的今年與/);
  });
});
