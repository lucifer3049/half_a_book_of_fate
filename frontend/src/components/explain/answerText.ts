/** 把回答與報告的片段組成純文字（003 tasks T027、T030、T060；FR-003、FR-015）。 */
import type { ExplainAnswer, ExplainFact, ExplainReportSection } from '../../api/explain';
import {
  HELP_LINES,
  UNKNOWN_FACT,
  factText,
  FINDINGS_BELOW,
  URGENT_REMINDER,
  fixedText,
  lacksAiAnswer,
  startsWithUrgent,
  termName,
  type FixedText,
} from '../../labels/explain';
import {
  SEE_A_DOCTOR,
  UNWELL_SEE_A_DOCTOR,
  findingsOf,
  spokenFinding,
} from '../../labels/findings';

export type Sections = readonly Pick<
  ExplainReportSection,
  'parts' | 'basis' | 'added_signals' | 'health'
>[];

/** 這些段落用到的命盤事實。 */
export function basisOf(sections: Sections): readonly ExplainFact[] {
  return sections.flatMap((section) => section.basis);
}

const HEALTH_FACT = /^(?:(?:before|after)\.)?signal\.health\./;

/**
 * 「命盤依據」要列的項目。已請使用者看醫生時不列健康的那一項：它的內容就是健康說明，會讀成在說原因
 * （FR-040）。AI 句子裡的名稱仍取自 {@link basisOf}。
 */
export function listedBasisOf(answer: ExplainAnswer): readonly ExplainFact[] {
  const basis = basisOf(answer.sections);
  return answer.see_doctor ? basis.filter(({ id }) => !HEALTH_FACT.test(id)) : basis;
}

/** 系統補上的依據與結論。 */
export function addedOf(sections: Sections): readonly ExplainFact[] {
  return sections.flatMap((section) => section.added_signals);
}

/** 健康說明；候選命盤各有一項。 */
export function healthOf(sections: Sections): readonly ExplainFact[] {
  return sections.flatMap((section) => section.health);
}

/** 畫面上看得到的所有依據。 */
export function factsOf(sections: Sections): readonly ExplainFact[] {
  return [...basisOf(sections), ...addedOf(sections), ...healthOf(sections)];
}

/** AI 文字提到的名詞代碼。 */
export function termsOf(sections: Sections): readonly string[] {
  return sections.flatMap(({ parts }) =>
    parts.flatMap((part) => (part.type === 'term' ? part.code : [])),
  );
}

/** 有 AI 文字或系統補上的內容，要附免責聲明（FR-033）。 */
export function needsDisclaimer(sections: Sections): boolean {
  return (
    paragraphsOf(sections).length > 0 ||
    addedOf(sections).length > 0 ||
    healthOf(sections).length > 0
  );
}

/** AI 說「換節前、換節後」，命盤頁一律說「交接前、交接後」；「換節奏」「換節能家電」不是這個意思。 */
function inPageWords(text: string): string {
  return text.replaceAll(/(?<!轉)換節(?![奏目日拍能省約慶氣稅數次點])/g, '交接');
}

/** 名稱以這些詞開頭；同一組的詞互相區別，AI 最後說的是哪一個才算數。 */
const LEADS: readonly (readonly string[])[] = [
  ['今年', '明年'],
  ['目前的大運', '下一步大運'],
  ['交接前', '交接後'],
  ['日主'],
];
/** 隔了這麼多字以內才算剛說過，例如「今年的主題看」。 */
const NEAR = 6;
/** 兩個一起說時，例如「今年以及明年的主題」，名稱要說清楚是哪一個。 */
const TOGETHER = '(?:以及|還有|還是|加上|[和與跟或及、，到至])';
const THIS_YEAR = /(?:[今明]年|同一?年)的$/;
const TWO_YEARS = new RegExp(`(?:[今明]年|\\d{4} ?年)${TOGETHER}[今明]年的$`);
/** 別人的日主不是這張命盤的日主。 */
const OF_SOMEBODY_ELSE = /(?:[他她]|對方|伴侶|另一半|先生|太太|爸爸?|媽媽?|孩子)的?$/;

/** `before` 的結尾剛說過 `lead`，之後沒有換句，也沒有說到別的人事物。 */
function hasJustSaid(before: string, lead: string, group: readonly string[]): boolean {
  const start = Math.max(...group.map((word) => before.lastIndexOf(word)));
  if (start < 0 || !before.startsWith(lead, start)) return false;
  const earlier = before.slice(0, start);
  if (group.some((word) => new RegExp(`${word}${TOGETHER}$`).test(earlier))) return false;
  if (lead === '日主' && OF_SOMEBODY_ELSE.test(earlier)) return false;
  const gap = before.slice(start + lead.length);
  return gap.length <= NEAR && !/[。；！？\n和與跟或及、]/.test(gap);
}

/** 接上依據的名稱；AI 剛說過的詞不再說一次，例如「今年是」接「今年丙午」寫成「今年是丙午」。 */
function withName(before: string, name: string): string {
  const [year] = /^\d{4} 年(?=的)/.exec(name) ?? [];
  if (year && THIS_YEAR.test(before) && !TWO_YEARS.test(before)) {
    return `${before.slice(0, -1)}（${year}）${name.slice(year.length)}`;
  }
  for (const group of LEADS) {
    const lead = group.find((word) => name.startsWith(word));
    if (!lead || !hasJustSaid(before, lead, group)) continue;
    const rest = name.slice(lead.length).replace(/^的/, '');
    // 「今年與日柱」「目前的大運（若已交運）」少了開頭就讀不通。
    return before + (/^[與（]/.test(rest) ? name : rest);
  }
  return before + name;
}

/** AI 文字分成段落，佔位代碼換成名稱；內容一律是純文字。 */
export function paragraphsOf(sections: Sections): readonly string[] {
  const names = new Map(basisOf(sections).map((fact) => [fact.id, factText(fact).name]));
  return sections.flatMap(({ parts }) =>
    parts
      .reduce((text, part) => {
        if (part.type === 'fact') {
          return withName(text, names.get(part.id) ?? UNKNOWN_FACT.name);
        }
        return text + (part.type === 'term' ? termName(part.code) : inPageWords(part.text));
      }, '')
      .split(/\n+/)
      .map((text) => text.trim())
      .filter((text) => text !== ''),
  );
}

/** 固定文案；沒有 AI 文字而有系統的說明時，指出說明在下面。 */
export function fixedOf(answer: ExplainAnswer): FixedText | null {
  const fixed = fixedText(answer.kind, answer.limited_reason, answer.is_urgent);
  const { sections } = answer;
  const hasOnlyFindings = paragraphsOf(sections).length === 0 && needsDisclaimer(sections);
  return fixed && hasOnlyFindings ? { ...fixed, text: fixed.text + FINDINGS_BELOW } : fixed;
}

/** 回答完成時朗讀的內容，次序和畫面相同；依據與固定說明留在畫面上。 */
export function spokenAnswer(answer: ExplainAnswer): string {
  const fixed = fixedOf(answer);
  const health = findingsOf(healthOf(answer.sections));
  return [
    ...(startsWithUrgent(answer) ? [URGENT_REMINDER] : []),
    ...(fixed ? [`${fixed.title}。`, fixed.text] : []),
    ...(answer.see_doctor && !answer.is_urgent ? [UNWELL_SEE_A_DOCTOR] : []),
    ...health.map(({ chart, statement, level }) =>
      [chart && `${chart}：`, statement, level].join(''),
    ),
    ...(health.length > 0 ? [SEE_A_DOCTOR] : []),
    ...paragraphsOf(answer.sections),
    ...findingsOf(addedOf(answer.sections)).map(spokenFinding),
    ...(lacksAiAnswer(answer) ? [HELP_LINES] : []),
  ].join(' ');
}
