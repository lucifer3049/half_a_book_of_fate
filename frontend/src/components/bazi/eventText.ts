/**
 * 大運與流年事件的文字（tasks T328；FR-089；contracts/ui-content.md §10）。兩處同一種寫法：行運的
 * 一方在前，每個干支都寫明屬於大運、流年或原局的哪個位置。
 */
import type { components } from '../../api/schema.gen';
import {
  BRANCH_POSITION_LABELS,
  EVENT_TYPE_LABELS,
  PILLAR_POSITION_LABELS,
  RELATION_TYPE_LABELS,
  STEM_POSITION_LABELS,
  branchName,
  stemName,
} from '../../labels';

type ChartEvent = components['schemas']['ChartEvent'];
type Member = components['schemas']['Member'];
type PillarPosition = components['schemas']['PillarPosition'];

/** 行運的一方。 */
export type Transit = '大運' | '流年';

/** 一個字，或整柱的天干與地支。 */
function ganzhiText(members: readonly Member[]): string {
  return members
    .map(({ kind, value }) => (kind === 'stem' ? stemName(value) : branchName(value)))
    .join('');
}

/** 原局的一方，例如「年干庚」「日支辰」；天干與地支都參與時寫「日柱庚辰」。 */
function natalText(position: PillarPosition, members: readonly Member[]): string {
  const kinds = new Set(members.map(({ kind }) => kind));
  if (kinds.size > 1) return PILLAR_POSITION_LABELS[position] + ganzhiText(members);
  const labels = kinds.has('stem') ? STEM_POSITION_LABELS : BRANCH_POSITION_LABELS;
  return labels[position] + ganzhiText(members);
}

/** 參與的各方：行運在前，原局照後端的年、月、日、時次序。 */
function participants({ members, target }: ChartEvent, transit: Transit): string[] {
  if (target.kind === 'dayun_step') {
    // 兩方的 `position` 都是 null，只能由次序分辨：前半是大運，後半是流年（data-model §1.14）。
    const half = members.length / 2;
    return [`流年${ganzhiText(members.slice(half))}`, `大運${ganzhiText(members.slice(0, half))}`];
  }
  const membersAt = (place: PillarPosition | null): Member[] =>
    members.filter(({ position }) => position === place);
  const natalPositions = new Set(members.flatMap(({ position }) => position ?? []));
  return [
    transit + ganzhiText(membersAt(null)),
    ...Array.from(natalPositions, (position) => natalText(position, membersAt(position))),
  ];
}

/**
 * 一筆事件分成換行時不拆開的幾段，例如「六沖：」「流年申、」「日支寅」；依序接起來就是完整的一句。
 */
export function eventUnits(event: ChartEvent, transit: Transit): string[] {
  const parts = participants(event, transit);
  const upgrade = event.upgrade_to ? `，升級為${RELATION_TYPE_LABELS[event.upgrade_to]}` : '';
  return [
    `${EVENT_TYPE_LABELS[event.type]}：`,
    ...parts.map((part, i) => part + (i < parts.length - 1 ? '、' : upgrade)),
  ];
}
