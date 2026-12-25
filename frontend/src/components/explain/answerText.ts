/** 把回答與報告的片段組成純文字（003 tasks T027、T030；FR-003、FR-015）。 */
import type { ExplainAnswer, ExplainFact, ExplainReportSection } from '../../api/explain';
import {
  HELP_LINES,
  UNKNOWN_FACT,
  factText,
  fixedText,
  lacksAiAnswer,
  termName,
} from '../../labels/explain';

type Sections = readonly Pick<ExplainReportSection, 'parts' | 'basis'>[];

/** 這些段落用到的命盤事實。 */
export function basisOf(sections: Sections): readonly ExplainFact[] {
  return sections.flatMap((section) => section.basis);
}

/** AI 文字分成段落，佔位代碼換成名稱；內容一律是純文字。 */
export function paragraphsOf(sections: Sections): readonly string[] {
  const names = new Map(basisOf(sections).map((fact) => [fact.id, factText(fact).name]));
  return sections.flatMap(({ parts }) =>
    parts
      .map((part) => {
        if (part.type === 'fact') return names.get(part.id) ?? UNKNOWN_FACT.name;
        return part.type === 'term' ? termName(part.code) : part.text;
      })
      .join('')
      .split(/\n+/)
      .map((text) => text.trim())
      .filter((text) => text !== ''),
  );
}

/** 回答完成時朗讀的內容。 */
export function spokenAnswer(answer: ExplainAnswer): string {
  const fixed = fixedText(answer.kind);
  const paragraphs = paragraphsOf(answer.sections);
  return [
    ...(fixed ? [`${fixed.title}。`, fixed.text] : []),
    ...paragraphs,
    ...(lacksAiAnswer(answer.kind) ? [HELP_LINES] : []),
  ].join(' ');
}
