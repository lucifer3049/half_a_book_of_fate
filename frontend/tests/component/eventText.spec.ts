/**
 * T322（eventText）：大運與流年事件的寫法（FR-037、FR-089；SC-032；contracts/ui-content.md §10）。
 *
 * - 事件物件手寫，成員次序照後端（data-model §1.14）：對原局的事件，原局在前、行運在後，整柱依序是
 *   原局天干、原局地支、行運天干、行運地支；流年對大運的事件，大運在前、流年在後，`position` 都是 null。
 * - 預期文字：ui-content §10 表中的例子照抄；其餘類型依同一個寫法，參與的干支取自素材的合沖刑害破與
 *   天剋地沖對照，例如丙剋庚、辰戌相沖，所以流年丙戌對日柱庚辰是歲剋日。
 * - 「|」標出可以換行的地方：冒號之後與每個頓號之後。
 */
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import { eventUnits } from '../../src/components/bazi/eventText';
import { EVENT_TYPE_LABELS } from '../../src/labels';

type ChartEvent = components['schemas']['ChartEvent'];
type EventType = components['schemas']['EventType'];
type Member = components['schemas']['Member'];
type Position = components['schemas']['PillarPosition'];

const STEMS = '甲乙丙丁戊己庚辛壬癸';
const BRANCHES = '子丑寅卯辰巳午未申酉戌亥';

/** 每個字一個成員：天干、地支，或整柱的天干與地支。 */
function members(chars: string, position: Position | null): Member[] {
  return [...chars].map((char): Member => {
    const stem = STEMS.indexOf(char);
    if (stem >= 0) return { position, kind: 'stem', value: stem };
    return { position, kind: 'branch', value: BRANCHES.indexOf(char) };
  });
}

/** 對原局的事件；`natal` 依年、月、日、時列出參與的字。 */
function natalEvent(
  type: EventType,
  natal: Partial<Record<Position, string>>,
  transit: string,
  upgradeTo: ChartEvent['upgrade_to'] = null,
): ChartEvent {
  const parts = Object.entries(natal) as [Position, string][];
  return {
    type,
    members: [
      ...parts.flatMap(([position, chars]) => members(chars, position)),
      ...members(transit, null),
    ],
    target: {
      kind: 'natal_pillar',
      position: parts.length === 1 ? parts[0]![0] : null,
      step: null,
    },
    upgrade_to: upgradeTo,
    rule_code: 'TEST',
  };
}

/** 流年對第 1 步大運的事件。 */
function dayunEvent(type: EventType, dayun: string, liunian: string): ChartEvent {
  return {
    type,
    members: [...members(dayun, null), ...members(liunian, null)],
    target: { kind: 'dayun_step', position: null, step: 1 },
    upgrade_to: null,
    rule_code: 'TEST',
  };
}

/** 20 種事件類型各一例。 */
const EXAMPLES: readonly {
  readonly text: string;
  readonly transit: '大運' | '流年';
  readonly event: ChartEvent;
}[] = [
  {
    text: '天干五合：|流年乙、|日干庚',
    transit: '流年',
    event: natalEvent('STEM_COMBINATION', { day: '庚' }, '乙'),
  },
  {
    text: '天干相沖：|大運甲、|年干庚',
    transit: '大運',
    event: natalEvent('STEM_CLASH', { year: '庚' }, '甲'),
  },
  {
    text: '地支六合：|大運申、|月支巳',
    transit: '大運',
    event: natalEvent('BRANCH_SIX_COMBINATION', { month: '巳' }, '申'),
  },
  {
    text: '生半合：|大運酉、|月支巳',
    transit: '大運',
    event: natalEvent('BRANCH_SHENG_HALF_HARMONY', { month: '巳' }, '酉'),
  },
  {
    text: '墓半合：|流年戌、|年支午',
    transit: '流年',
    event: natalEvent('BRANCH_MU_HALF_HARMONY', { year: '午' }, '戌'),
  },
  {
    text: '六沖：|流年申、|日支寅',
    transit: '流年',
    event: natalEvent('BRANCH_CLASH', { day: '寅' }, '申'),
  },
  {
    text: '六害：|流年丑、|年支午',
    transit: '流年',
    event: natalEvent('BRANCH_HARM', { year: '午' }, '丑'),
  },
  {
    text: '三刑（兩兩）：|大運申、|時支巳',
    transit: '大運',
    event: natalEvent('BRANCH_PUNISHMENT_PAIR', { hour: '巳' }, '申'),
  },
  {
    text: '三刑（整組）：|大運申、|年支寅、|月支巳',
    transit: '大運',
    event: natalEvent('BRANCH_PUNISHMENT_FULL', { year: '寅', month: '巳' }, '申'),
  },
  {
    text: '子卯刑：|流年子、|時支卯',
    transit: '流年',
    event: natalEvent('BRANCH_ZI_MAO_PUNISHMENT', { hour: '卯' }, '子'),
  },
  {
    text: '自刑：|流年辰、|日支辰',
    transit: '流年',
    event: natalEvent('BRANCH_SELF_PUNISHMENT', { day: '辰' }, '辰'),
  },
  {
    text: '六破：|流年丑、|日支辰',
    transit: '流年',
    event: natalEvent('BRANCH_DESTRUCTION', { day: '辰' }, '丑'),
  },
  {
    text: '與原局兩支補成三合局：|流年辰、|年支申、|日支子',
    transit: '流年',
    event: natalEvent('COMPLETES_THREE_HARMONY', { year: '申', day: '子' }, '辰'),
  },
  {
    text: '與原局兩支補成三會局：|大運卯、|月支寅、|時支辰',
    transit: '大運',
    event: natalEvent('COMPLETES_THREE_MEETING', { month: '寅', hour: '辰' }, '卯'),
  },
  {
    text: '拱合填實：|流年子、|年支申、|日支辰，升級為三合局',
    transit: '流年',
    event: natalEvent('ARCH_FILLED', { year: '申', day: '辰' }, '子', 'BRANCH_THREE_HARMONY'),
  },
  {
    text: '行運伏吟：|大運庚辰、|日柱庚辰',
    transit: '大運',
    event: natalEvent('XINGYUN_FUYIN', { day: '庚辰' }, '庚辰'),
  },
  {
    text: '反吟：|流年甲戌、|日柱庚辰',
    transit: '流年',
    event: natalEvent('FANYIN', { day: '庚辰' }, '甲戌'),
  },
  {
    text: '天剋地沖（歲剋日）：|流年丙戌、|日柱庚辰',
    transit: '流年',
    event: natalEvent('SUI_KE_RI', { day: '庚辰' }, '丙戌'),
  },
  {
    text: '天剋地沖（日剋歲）：|流年甲戌、|日柱庚辰',
    transit: '流年',
    event: natalEvent('RI_KE_SUI', { day: '庚辰' }, '甲戌'),
  },
  {
    text: '歲運並臨：|流年甲辰、|大運甲辰',
    transit: '流年',
    event: dayunEvent('SUIYUN_BINGLIN', '甲辰', '甲辰'),
  },
];

/** 各段之間以「|」連接，換行的位置也一起比對。 */
function textWithBreaks(event: ChartEvent, transit: '大運' | '流年'): string {
  return eventUnits(event, transit).join('|');
}

describe('事件的寫法（T322；FR-089；ui-content §10）', () => {
  it.each(EXAMPLES)('$text', ({ text, transit, event }) => {
    expect(textWithBreaks(event, transit)).toBe(text);
  });

  it('例子涵蓋全部 20 種事件類型（自檢）', () => {
    const covered = EXAMPLES.map(({ event }) => event.type).sort();
    expect(covered).toHaveLength(20);
    expect(covered).toEqual(Object.keys(EVENT_TYPE_LABELS).sort());
  });

  it.each([
    { position: 'year', name: '年' },
    { position: 'month', name: '月' },
    { position: 'day', name: '日' },
    { position: 'hour', name: '時' },
  ] as const)('$name柱的天干、地支與整柱，各自寫出位置', ({ position, name }) => {
    const events = [
      natalEvent('STEM_CLASH', { [position]: '庚' }, '甲'),
      natalEvent('BRANCH_CLASH', { [position]: '辰' }, '戌'),
      natalEvent('FANYIN', { [position]: '庚辰' }, '甲戌'),
    ];
    expect(events.map((event) => textWithBreaks(event, '大運'))).toEqual([
      `天干相沖：|大運甲、|${name}干庚`,
      `六沖：|大運戌、|${name}支辰`,
      `反吟：|大運甲戌、|${name}柱庚辰`,
    ]);
  });

  it.each([
    { text: '天干五合：|流年丁、|大運壬', event: dayunEvent('STEM_COMBINATION', '壬', '丁') },
    { text: '地支六合：|流年午、|大運未', event: dayunEvent('BRANCH_SIX_COMBINATION', '未', '午') },
    { text: '反吟：|流年丙午、|大運壬子', event: dayunEvent('FANYIN', '壬子', '丙午') },
  ])('流年對大運：後端把大運列在前面，仍先寫流年（$text）', ({ text: expected, event }) => {
    expect(textWithBreaks(event, '流年')).toBe(expected);
  });
});
