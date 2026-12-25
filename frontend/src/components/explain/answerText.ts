/** 把回答的片段組成純文字（003 tasks T027；FR-003、FR-015）。 */
import type { ExplainAnswer, ExplainFact } from '../../api/explain';
import { UNKNOWN_FACT, factText, fixedText, termName } from '../../labels/explain';

/** 這則回答用到的命盤事實。 */
export function basisOf(answer: ExplainAnswer): readonly ExplainFact[] {
  return answer.sections.flatMap((section) => section.basis);
}

/** AI 文字分成段落，佔位代碼換成名稱；內容一律是純文字。 */
export function paragraphsOf(answer: ExplainAnswer): readonly string[] {
  const names = new Map(basisOf(answer).map((fact) => [fact.id, factText(fact).name]));
  return answer.sections.flatMap(({ parts }) =>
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
  const paragraphs = paragraphsOf(answer);
  return [...(fixed ? [`${fixed.title}。`, fixed.text] : []), ...paragraphs].join(' ');
}
