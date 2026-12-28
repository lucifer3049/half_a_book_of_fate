/** 把回答與報告的片段組成純文字（003 tasks T027、T030、T060；FR-003、FR-015）。 */
import type { ExplainAnswer, ExplainFact, ExplainReportSection } from '../../api/explain';
import {
  HELP_LINES,
  UNKNOWN_FACT,
  factText,
  FINDINGS_BELOW,
  fixedText,
  lacksAiAnswer,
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

/** AI 說「換節前、換節後」，命盤頁一律說「交接前、交接後」；「換節奏」不是這個意思。 */
function inPageWords(text: string): string {
  return text.replaceAll(/換節(?![奏目日拍])/g, '交接');
}

/** AI 文字分成段落，佔位代碼換成名稱；內容一律是純文字。 */
export function paragraphsOf(sections: Sections): readonly string[] {
  const names = new Map(basisOf(sections).map((fact) => [fact.id, factText(fact).name]));
  return sections.flatMap(({ parts }) =>
    parts
      .map((part) => {
        if (part.type === 'fact') return names.get(part.id) ?? UNKNOWN_FACT.name;
        return part.type === 'term' ? termName(part.code) : inPageWords(part.text);
      })
      .join('')
      .split(/\n+/)
      .map((text) => text.trim())
      .filter((text) => text !== ''),
  );
}

/** 固定文案；沒有 AI 文字而有系統的說明時，指出說明在下面。 */
export function fixedOf(answer: ExplainAnswer): FixedText | null {
  const fixed = fixedText(answer.kind, answer.limited_reason);
  const { sections } = answer;
  const hasOnlyFindings = paragraphsOf(sections).length === 0 && needsDisclaimer(sections);
  return fixed && hasOnlyFindings ? { ...fixed, text: fixed.text + FINDINGS_BELOW } : fixed;
}

/** 回答完成時朗讀的內容，次序和畫面相同；依據與固定說明留在畫面上。 */
export function spokenAnswer(answer: ExplainAnswer): string {
  const fixed = fixedOf(answer);
  const health = findingsOf(healthOf(answer.sections));
  return [
    ...(fixed ? [`${fixed.title}。`, fixed.text] : []),
    ...(answer.see_doctor ? [UNWELL_SEE_A_DOCTOR] : []),
    ...health.map(({ chart, statement, level }) =>
      [chart && `${chart}：`, statement, level].join(''),
    ),
    ...(health.length > 0 ? [SEE_A_DOCTOR] : []),
    ...paragraphsOf(answer.sections),
    ...findingsOf(addedOf(answer.sections)).map(spokenFinding),
    ...(lacksAiAnswer(answer) ? [HELP_LINES] : []),
  ].join(' ');
}
