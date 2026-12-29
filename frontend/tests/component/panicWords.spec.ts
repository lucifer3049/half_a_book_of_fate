/**
 * T369（panicWords）：恐慌用語的共用比對（FR-065、FR-092；SC-021；contracts/ui-content.md §11 的
 * `forbidden`）。
 *
 * 只放行兩處：名稱節點整段恰為「災煞」，以及「出處」欄位裡寫出篇名的那一句；放行處換成分隔符再比對。
 * 同樣的文字出現在別的位置、一般敘述裡的「災煞」，以及其他含「災」的字串都要抓到。
 */
import { describe, expect, it } from 'vitest';
import contract from '../../../specs/002-bazi-chart/contracts/shensha-notes.json';
import { panicWordsIn, placedTexts, type PlacedText, type TextPlace } from '../panicWords';
import { PANIC_WORDS } from './panic-words-support';

const NAME = '災煞';
const CHAPTER = '《三命通會》卷三〈論災煞〉。';
const PLACES: readonly TextPlace[] = ['name', 'source', 'other'];

function wordsFound(...texts: PlacedText[]): string[] {
  return panicWordsIn(texts, PANIC_WORDS);
}

describe('放行的兩處（新行為）', () => {
  it('名稱節點的「災煞」', () => {
    expect(wordsFound({ place: 'name', text: NAME })).toEqual([]);
  });

  it('「出處」欄位裡寫出篇名的那一句', () => {
    expect(wordsFound({ place: 'source', text: CHAPTER })).toEqual([]);
    expect(wordsFound({ place: 'source', text: contract.notes.zaisha.source })).toEqual([]);
  });

  it('換成分隔符，前後的文字不會接成別的詞', () => {
    expect(
      wordsFound(
        { place: 'other', text: '血' },
        { place: 'name', text: NAME },
        { place: 'other', text: '光' },
      ),
    ).toEqual([]);
    expect(wordsFound({ place: 'source', text: `血${CHAPTER}光` })).toEqual([]);
  });
});

describe('仍要抓到的（回歸）', () => {
  it.each<PlacedText>([
    { place: 'other', text: NAME },
    { place: 'source', text: NAME },
    { place: 'other', text: CHAPTER },
    { place: 'name', text: CHAPTER },
  ])('放行的文字換了位置：$place「$text」', (placed) => {
    expect(wordsFound(placed)).toEqual(['災']);
  });

  it.each(
    ['災煞臨門', '命中帶有災煞就容易出事', '天災', '火災煞'].flatMap((text) =>
      PLACES.map((place) => ({ place, text })),
    ),
  )('其他含「災」的字串：$place「$text」', (placed) => {
    expect(wordsFound(placed)).toEqual(['災']);
  });

  it('「出處」只放行那一句：篇名寫得不完整，或同一段另有「災」', () => {
    expect(wordsFound({ place: 'source', text: '〈論災煞〉' })).toEqual(['災']);
    expect(wordsFound({ place: 'source', text: `${CHAPTER}天災也算。` })).toEqual(['災']);
  });

  it('放行一處，不影響其他節點', () => {
    expect(
      wordsFound({ place: 'name', text: NAME }, { place: 'other', text: '有災煞要小心' }),
    ).toEqual(['災', '小心']);
  });

  it.each(['凶', '災', '血光', '危險', '小心', '厄運'])('SC-021 點名的「%s」', (word) => {
    for (const place of PLACES) expect(wordsFound({ place, text: `有${word}。` })).toEqual([word]);
  });

  it('被標籤切成兩個節點的詞', () => {
    expect(wordsFound({ place: 'other', text: '血' }, { place: 'other', text: '光' })).toEqual([
      '血光',
    ]);
  });

  it('沒有恐慌用語時是空的', () => {
    expect(
      wordsFound({ place: 'name', text: '六厄' }, { place: 'source', text: '《三命通會》' }),
    ).toEqual([]);
  });
});

describe('讀出文字節點', () => {
  it('依畫面次序列出，分成名稱、出處與其他', () => {
    const block = document.createElement('div');
    block.innerHTML = [
      '<p class="shensha-line"><span>列</span></p>',
      '<strong class="shensha-name">清單</strong>',
      '<details><summary><span class="note__name">說明</span><span>年柱</span></summary>',
      '<dl><div><dt>容易搞混</dt><dd>甲</dd></div><div><dt>出處</dt><dd>乙<b>丙</b></dd></div></dl>',
      '</details>',
    ].join('');
    expect(placedTexts(block)).toEqual([
      { place: 'name', text: '列' },
      { place: 'name', text: '清單' },
      { place: 'name', text: '說明' },
      { place: 'other', text: '年柱' },
      { place: 'other', text: '容易搞混' },
      { place: 'other', text: '甲' },
      { place: 'other', text: '出處' },
      { place: 'source', text: '乙' },
      { place: 'source', text: '丙' },
    ]);
  });

  it('名稱裡另有文字時不算名稱，「災煞」不放行', () => {
    const block = document.createElement('div');
    block.innerHTML = '<strong class="shensha-name">災煞<b>臨門</b></strong>';
    expect(panicWordsIn(placedTexts(block), PANIC_WORDS)).toEqual(['災']);
    block.innerHTML = '<strong class="shensha-name">災煞</strong>';
    expect(panicWordsIn(placedTexts(block), PANIC_WORDS)).toEqual([]);
  });
});
