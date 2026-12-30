/**
 * 解讀依據的合成資料與核准文字（003 tasks T058；FR-033～FR-035、FR-038～FR-040）。
 *
 * 文字逐字抄自 spec FR-033～FR-035 與素材 §16.10.4～§16.10.6（專案負責人 2026-12-27 核准），不從
 * `src/labels/explain.ts` 匯入。代碼、方向與來源抄自素材 §16.10.1～§16.10.3 與 data-model §1.3。
 * 元件測試與 E2E 共用，所以這裡不使用任何測試框架。
 */
import type { components } from '../../../src/api/explain.gen';

export type Fact = components['schemas']['ExplainFact'];
type Params = Fact['params'];

// --- 固定說明（FR-033～FR-035） --------------------------------------------------------

export const DISCLAIMER =
  '免責聲明：本內容由 AI 依傳統八字說法整理，可能有錯，僅供參考與建議，不保證結果，也不能代替專業意見。工作、金錢、感情等決定，請依實際情況自行判斷；健康、法律、投資問題，請找合格的專業人員。';
/** 緊接在健康說明之後。 */
export const SEE_A_DOCTOR = '這是傳統說法，不是診斷。身體不舒服請看醫生。';
/** 問別的事而順帶提到症狀，或提到懷孕或生病時（FR-040，專案負責人 2026-12-30 核准）。 */
export const UNWELL = '身體不舒服請看醫生。如果是突然發生或很嚴重，請立刻就醫或打 119。';
/** 提到緊急狀況時取代 {@link UNWELL}（FR-040「定案緊急提醒」，專案負責人 2026-12-30 核准）。 */
export const URGENT =
  '你說的情況可能很緊急，請立刻就醫或打 119，不要自己開車。如果你不在台灣，請聯絡當地的緊急電話。';
/** 只問緊急狀況時，固定文案的標題與最後一句（FR-033）。 */
export const URGENT_TITLE = '請立刻就醫';
export const NOT_FROM_A_CHART = '命盤不能判斷身體狀況。';
/** 有解讀依據時附在旁邊。 */
export const SIMPLIFIED =
  '傳統說法的成立條件由本站簡化，沒有配合身強身弱、用神與大運，可能和其他命理師不同。';
export const COMPILED = '這一項是本站整理的，不是古籍原文。';
/** 報告的命盤依據收合，所以整份再說一次；改自 {@link COMPILED}，待專案負責人核准。 */
export const SOME_COMPILED = '有些依據是本站整理的，不是古籍原文。';
export const HOUR_OPEN = '時辰不詳，補上時辰後結論可能改變。';
export const YEAR_STARTS = '每一年從立春（約 2 月 4 日）開始。';

// --- 健康（§16.10.4） ------------------------------------------------------------------

/** 依日主的五行。 */
export const HEALTH = {
  wood: '傳統上認為比較需要留意筋骨和肝膽，較容易有筋骨痠痛、關節不適。',
  fire: '傳統上認為比較需要留意心、眼睛和口舌，較容易有眼睛不適、口腔或喉嚨不適。',
  earth: '傳統上認為比較需要留意脾胃，較容易有消化不良、胃部不適、食慾不好。',
  metal: '傳統上認為比較需要留意肺和大腸，較容易有咳嗽、痰多、痔瘡。',
  water: '傳統上認為比較需要留意腎、膀胱和腰，較容易有泌尿不適、腰痠膝痛、怕冷。',
} as const;
export const LEVELS = {
  clear: '命盤上這方面的跡象較明顯。',
  slight: '命盤上這方面的跡象略有一些。',
} as const;
export const HEALTH_NONE = '從命盤看不出特別需要留意的部位。';
export const HEALTH_NONE_YET = '目前看得到的柱沒有明顯跡象，補上時辰後可能改變。';
export const OUR_THRESHOLD = '程度的門檻由本站訂定';

// --- 其他固定文字（§16.10.5、§16.10.6） ------------------------------------------------

export const RELIEF = {
  money: '命盤同時有食傷或官殺，傳統上認為可以緩和：靠專長換收入，或照規則分錢。',
  officer: '命盤同時有印或財，傳統上認為可以緩和：靠專業與資歷說話，或把衝突變成實際成果。',
  talent: '命盤同時有財，傳統上認為可以緩和：先做有人願意付錢的題目。',
} as const;
export const UNDETERMINED = '資料不足，這一項無法判定。';
export const NATAL_NONE = '從命盤本身看不出這方面有明顯的有利或不利。';
export const YEARS_NONE = '接下來十年，沒有這方面的年份依據。';

// --- 每個代碼與值 ----------------------------------------------------------------------

export interface Finding {
  readonly fact: Fact;
  /** 核准的顯示文字；官印與殺印都有時是兩句。 */
  readonly says: readonly string[];
}

type Direction = 'favorable' | 'unfavorable' | 'mixed' | 'neutral';
type Origin = 'traditional' | 'compiled';

interface Rule {
  readonly direction: Direction;
  readonly origin: Origin;
  readonly evidence: readonly string[];
}

const TEN_GOD_PLACES = ['pillar.month.stem', 'pillar.year.hidden.benqi'];
const DAY_BRANCH = ['pillar.day.branch'];

function rule(
  direction: Direction,
  origin: Origin,
  evidence: readonly string[] = TEN_GOD_PLACES,
): Rule {
  return { direction, origin, evidence };
}

function finding(id: string, { direction, origin, evidence }: Rule, more: Params = {}): Fact {
  const params: Params = { direction, origin, evidence: [...evidence], ...more };
  return { id: `signal.${id}`, candidate: null, params };
}

/** 不利與好壞都有：命盤本身（§16.10.5）。 */
const NATAL_WARNINGS: readonly (readonly [string, Rule, string])[] = [
  [
    'work.hurting_officer',
    rule('unfavorable', 'traditional'),
    '傳統上認為比較容易和主管或制度起衝突，話說得太直也容易惹上是非。做法：不同的意見先寫下來再私下談，重要的事留下書面紀錄。',
  ],
  [
    'work.mixed_officer',
    rule('unfavorable', 'traditional', ['pillar.year.stem', 'pillar.hour.stem']),
    '傳統上認為工作上比較容易有是非，或遇到兩邊要求不一樣的情形。做法：先確認誰有最後決定權，把分工寫清楚。',
  ],
  [
    'work.talent_blocked',
    rule('unfavorable', 'traditional'),
    '傳統上認為想法和才華比較不容易發揮，容易想得多、拿出來的少。做法：把目標拆小，固定拿出一個小成果給人看。',
  ],
  [
    'money.peer_rob',
    rule('unfavorable', 'traditional', ['pillar.hour.stem', 'pillar.month.hidden.benqi']),
    '傳統上認為錢比較容易被分走，合夥或借貸也比較容易有糾紛。做法：合夥前先寫清楚出資與分潤，借錢給人以不影響自己的生活為限。',
  ],
  [
    'love.day_clash',
    rule('unfavorable', 'traditional', ['relation.day_hour.branch_clash']),
    '傳統上認為關係或居住比較容易起伏、變動。做法：遇到大的變動先談好時間與分工，吵起來時先停一下再談。',
  ],
  [
    'love.day_friction',
    rule('unfavorable', 'traditional', ['relation.month_day.branch_harm']),
    '傳統上認為相處時比較容易有摩擦，或有委屈沒說出口。做法：在意的事早一點說，一次只談一件。',
  ],
  [
    'love.day_combine_mixed',
    rule('mixed', 'compiled', [
      'relation.day_hour.branch_six_combination',
      'relation.day_hour.branch_destruction',
    ]),
    '本站依傳統說法整理：彼此容易靠近，也比較容易互相牽制、留下疙瘩。做法：靠近的同時，把自己的界線說清楚。',
  ],
  [
    'family.early_clash',
    rule('unfavorable', 'traditional', ['relation.year_month.branch_clash']),
    '傳統上認為早年的環境比較容易有變動，和父母相處的時間可能比較少。做法：現在可以固定聯絡，不必等對方先開口。',
  ],
  [
    'family.child_clash',
    rule('unfavorable', 'traditional', ['relation.month_hour.branch_clash']),
    '傳統上認為和孩子或晚輩相處的時間可能比較少，需要多花心思。做法：固定留一段不談功課和工作的相處時間。',
  ],
  [
    'family.combine_mixed',
    rule('mixed', 'compiled', ['relation.year_month.branch_six_combination']),
    '本站依傳統說法整理：和家人容易親近，也比較容易互相干涉。做法：幫忙之前先問對方需不需要。',
  ],
  [
    'family.wealth_breaks_seal',
    rule('unfavorable', 'traditional'),
    '傳統上認為早年的學習或家庭環境比較容易受影響，和母親或長輩的相處需要多花心思。做法：想學的東西現在補上，不必和別人比進度。',
  ],
];

/** 不利與好壞都有：年份（§16.10.5）。 */
const YEAR_WARNINGS: readonly (readonly [string, Rule, string])[] = [
  [
    'work.clash_month',
    rule('unfavorable', 'compiled', ['pillar.month.branch']),
    '本站依傳統說法整理：這一年工作或生活環境比較容易變動。做法：提早更新履歷，留幾個月的生活費，重要的決定多給自己一點時間。',
  ],
  [
    'work.hurting_officer',
    rule('unfavorable', 'traditional', ['pillar.month.stem']),
    '傳統上認為這一年比較容易和主管或制度不合。做法：重要的溝通留下紀錄，想離開時先談好下一步再提。',
  ],
  [
    'money.peer_rob',
    rule('unfavorable', 'traditional', ['pillar.month.stem']),
    '傳統上認為這一年開銷和分錢的事比較多，合夥或借貸也比較容易有糾紛。做法：大筆支出先列預算，不替人作保。',
  ],
  [
    'love.day_clash',
    rule('unfavorable', 'traditional', DAY_BRANCH),
    '傳統上認為這一年關係或居住比較容易變動。做法：搬家、分隔兩地這類安排先一起談好，小事不要累積。',
  ],
  [
    'love.day_combine_mixed',
    rule('mixed', 'compiled', DAY_BRANCH),
    '本站依傳統說法整理：這一年比較容易靠近，也比較容易互相牽制。做法：進展可以慢一點，先把期待說清楚。',
  ],
];

const OFFICER = '傳統上認為比較容易得到長輩、主管提攜，名聲也比較好。';
const KILLINGS = '傳統上認為比較能把壓力變成職權與專業。';
const YEAR_OFFICER = '傳統上認為這一年比較容易得到長輩、主管提攜。';
const YEAR_KILLINGS = '傳統上認為這一年比較能把壓力變成職權與專業。';

const STYLES = {
  stable: '傳統上認為比較適合制度清楚的組織，靠資歷與信用往上。',
  expert: '傳統上認為比較適合專業技術、接案或自由業。',
  lead: '傳統上認為比較適合帶人、管理或開創。',
  scholar: '傳統上認為比較適合學術、研究，或靠專業建立權威。',
  partner: '傳統上認為比較適合和人一起做、帶團隊。',
};
const STARTUP = {
  either: '本站依傳統說法整理：上班與自己做都可以，先在職試做。',
  either_careful: '本站依傳統說法整理：上班與自己做都可以，先在職試做；合夥與出資要小心。',
  self: '本站依傳統說法整理：比較適合自己做。',
  self_careful: '本站依傳統說法整理：可以自己做，合夥與出資要小心。',
  not_fund_first: '本站依傳統說法整理：比較不適合一開始就自己出資。',
  build_first: '本站依傳統說法整理：比較適合先在組織裡累積。',
  with_partners: '本站依傳統說法整理：比較適合找人一起做。',
  unclear: '從命盤看不出適不適合創業的明顯傾向。',
};
const MONEY_PATTERN = {
  steady: '本站依傳統說法整理：錢比較偏穩定累積。',
  swinging: '本站依傳統說法整理：錢比較偏起伏、機會型。',
  mixed: '本站依傳統說法整理：錢的來源穩定型和機會型都有。',
  unclear: '從命盤看不出錢的明顯型態，這不表示會缺錢。',
};
/** 對象類型的特質，依十神。 */
const TRAITS = {
  bijian: '獨立、有主見',
  jiecai: '外向、講義氣',
  shishen: '溫厚、樂觀',
  shangguan: '聰明、有表現力',
  zhengcai: '踏實、重信用',
  piancai: '大方、善交際',
  zhengguan: '正直、守規矩',
  qisha: '果決、有魄力',
  zhengyin: '仁慈、好學',
  pianyin: '敏感、愛鑽研',
};

/** 有利與中性，以及「看不出」（§16.10.6）；同一個代碼的每一種值各一筆。 */
const NATAL_CONCLUSIONS: readonly (readonly [string, Rule, Params, ...string[]])[] = [
  ...Object.entries(STYLES).map(
    ([style, text]) =>
      [`work.style.${style}`, rule('neutral', 'traditional'), { value: style }, text] as const,
  ),
  ['work.officer_seal', rule('favorable', 'traditional'), { value: 'officer' }, OFFICER],
  ['work.officer_seal', rule('favorable', 'traditional'), { value: 'killings' }, KILLINGS],
  ['work.officer_seal', rule('favorable', 'traditional'), { value: 'both' }, OFFICER, KILLINGS],
  ...Object.entries(STARTUP).map(
    ([value, text]) => ['work.startup', rule('neutral', 'compiled'), { value }, text] as const,
  ),
  [
    'money.output_wealth',
    rule('favorable', 'traditional'),
    {},
    '傳統上認為手藝、專業或表達比較容易換成收入。',
  ],
  ...Object.entries(MONEY_PATTERN).map(
    ([value, text]) => ['money.pattern', rule('neutral', 'compiled'), { value }, text] as const,
  ),
  [
    'love.day_combine',
    rule('favorable', 'compiled', ['relation.day_hour.branch_six_combination']),
    {},
    '本站依傳統說法整理：和伴侶比較容易親近、彼此牽引。',
  ],
  ...Object.entries(TRAITS).map(
    ([value, trait]) =>
      [
        'love.partner_type',
        rule('neutral', 'compiled', ['pillar.day.hidden.benqi']),
        { value },
        `本站依傳統說法整理：比較容易遇到或合得來的，是${trait}的人。`,
      ] as const,
  ),
  [
    'family.early_combine',
    rule('favorable', 'compiled', ['relation.year_month.branch_six_combination']),
    {},
    '本站依傳統說法整理：早年和家人比較親近。',
  ],
  [
    'family.child_combine',
    rule('favorable', 'compiled', ['relation.day_hour.branch_six_combination']),
    {},
    '本站依傳統說法整理：和孩子或晚輩比較親近。',
  ],
];

const YEAR_CONCLUSIONS: readonly (readonly [string, Rule, Params, ...string[]])[] = [
  ['work.officer_seal', rule('favorable', 'traditional'), { value: 'officer' }, YEAR_OFFICER],
  ['work.officer_seal', rule('favorable', 'traditional'), { value: 'killings' }, YEAR_KILLINGS],
  [
    'work.officer_seal',
    rule('favorable', 'traditional'),
    { value: 'both' },
    YEAR_OFFICER,
    YEAR_KILLINGS,
  ],
  [
    'work.travel_horse',
    rule('neutral', 'traditional', ['pillar.hour.branch', 'shensha.yima.hour']),
    {},
    '傳統上認為這一年比較容易搬遷、出國或調動職務。',
  ],
  [
    'money.output_wealth',
    rule('favorable', 'traditional'),
    {},
    '傳統上認為這一年專業或作品比較容易換成收入。',
  ],
  [
    'love.day_combine',
    rule('favorable', 'compiled', DAY_BRANCH),
    {},
    '本站依傳統說法整理：這一年比較容易靠近、有進展。',
  ],
];

/** 看不出傾向的說明：沒有來源，也沒有依據。 */
function statement(id: string, text: string, more: Params = {}): Finding {
  const params: Params = { direction: 'neutral', ...more };
  return { fact: { id: `signal.${id}`, candidate: null, params }, says: [text] };
}

/** 年份依據的合成年份。 */
const YEAR = 2029;

export const WARNINGS: readonly Finding[] = [
  ...NATAL_WARNINGS.map(([id, which, text]) => ({ fact: finding(id, which), says: [text] })),
  ...YEAR_WARNINGS.map(([id, which, text]) => ({
    fact: finding(`y${YEAR}.${id}`, which, { year: YEAR }),
    says: [text],
  })),
];

export const NOTHING_FOUND: readonly Finding[] = [
  statement('work.style.none', '從命盤看不出明顯的做事傾向。', { value: 'none' }),
  ...['work', 'money', 'love', 'family'].map((topic) =>
    statement(`${topic}.natal.none`, NATAL_NONE),
  ),
  ...['work', 'money', 'love'].map((topic) => statement(`${topic}.years.none`, YEARS_NONE)),
];

export const CONCLUSIONS: readonly Finding[] = [
  ...NATAL_CONCLUSIONS.map(([id, which, more, ...says]) => ({
    fact: finding(id, which, more),
    says,
  })),
  ...YEAR_CONCLUSIONS.map(([id, which, more, ...says]) => ({
    fact: finding(`y${YEAR}.${id}`, which, { ...more, year: YEAR }),
    says,
  })),
  ...NOTHING_FOUND,
];

// --- 組出測試要用的依據 ----------------------------------------------------------------

function said({ says }: Finding): string {
  return says.join('');
}

/** 取一筆依據的複本；`more` 補上 `value`、`relief`、`partial` 等內容。 */
export function warning(id: string, more: Params = {}): Fact {
  return copyOf(WARNINGS, id, more);
}

/** 同上，取自有利、中性與「看不出」；有多種值時以 `value` 指定。 */
export function conclusion(id: string, more: Params = {}): Fact {
  return copyOf(CONCLUSIONS, id, more);
}

function match(list: readonly Finding[], id: string, value?: unknown): Finding {
  const found = list.find(
    ({ fact }) =>
      fact.id === `signal.${id}` && (value === undefined || fact.params.value === value),
  );
  if (!found) throw new Error(`沒有 ${id} 的合成資料`);
  return found;
}

function copyOf(list: readonly Finding[], id: string, more: Params): Fact {
  const { fact } = match(list, id, more.value);
  return { ...fact, params: { ...fact.params, ...more } };
}

/** 核准的顯示文字。 */
export function textOf(id: string, value?: string): string {
  return said(match([...WARNINGS, ...CONCLUSIONS], id, value));
}

/** 年份依據換成另一年；文字與 {@link YEAR} 那一筆相同。 */
export function inYear(year: number, id: string, more: Params = {}): Fact {
  const { fact } = match([...WARNINGS, ...CONCLUSIONS], `y${YEAR}.${id}`, more.value);
  return { ...fact, id: `signal.y${year}.${id}`, params: { ...fact.params, ...more, year } };
}

export function yearText(id: string, value?: string): string {
  return textOf(`y${YEAR}.${id}`, value);
}

/** 無法判定：只有原因代碼（data-model §1.3）。 */
export function undetermined(id: string, reason: string): Fact {
  return { id: `signal.${id}`, candidate: null, params: { reason } };
}

/** 其中一張候選命盤的依據；`evidence` 的代碼也帶前綴。 */
export function ofCandidate(candidate: 'before' | 'after', fact: Fact): Fact {
  const { evidence } = fact.params;
  const prefixed = Array.isArray(evidence) ? evidence.map((id) => `${candidate}.${id}`) : null;
  return {
    id: `${candidate}.${fact.id}`,
    candidate,
    params: { ...fact.params, ...(prefixed && { evidence: prefixed }) },
  };
}

export function healthFinding(
  value: keyof typeof HEALTH,
  level: keyof typeof LEVELS,
  more: Params = {},
): Fact {
  return finding('health.controlled', rule('unfavorable', 'traditional'), {
    level,
    value,
    ...more,
  });
}

export function healthNone(more: Params = {}): Fact {
  return {
    id: 'signal.health.natal.none',
    candidate: null,
    params: { direction: 'neutral', ...more },
  };
}
