/**
 * 解讀依據的顯示文字（003 tasks T060；FR-033～FR-035、FR-038～FR-040；data-model §1.3）。
 *
 * 說明、做法、緩和與健康的句子由專案負責人逐字核准（素材 §16.10.4～§16.10.6），每一句寫在同一個字串裡，
 * 後端的 `test_fixed_texts.py` 會逐字核對。符合與否、方向、次序與要補上哪些都由後端決定，這裡只把代碼換成
 * 文字，並把同一項的多個年份寫成一句。
 */
import type { ExplainFact } from '../api/explain';
import {
  EVENT_TYPE_LABELS,
  FUYIN_TYPE_LABELS,
  PILLAR_POSITION_LABELS,
  QI_POSITION_LABELS,
  RELATION_TYPE_LABELS,
  SHENSHA_LABELS,
  SHENSHA_NEUTRAL_NOTE,
  TRANSITION_CONDITION_LABELS,
  UNDETERMINED_REASON_LABELS,
  nameIn,
  type Names,
} from './index';

export const CANDIDATES: Names = {
  before: TRANSITION_CONDITION_LABELS.before_transition,
  after: TRANSITION_CONDITION_LABELS.after_transition,
};
export const RELATION_NAMES: Names = {
  ...RELATION_TYPE_LABELS,
  ...FUYIN_TYPE_LABELS,
  ...EVENT_TYPE_LABELS,
};

// --- 固定說明 --------------------------------------------------------------------------

/** 緊接在健康說明之後（FR-033）。 */
export const SEE_A_DOCTOR = '這是傳統說法，不是診斷。身體不舒服請看醫生。';
/** 問別的事而順帶提到症狀時（FR-040，逐字核定）；這時沒有健康說明。 */
export const UNWELL_SEE_A_DOCTOR = '身體不舒服請看醫生。';
/** 程度的句子旁（素材 §16.10.4）。 */
export const HEALTH_THRESHOLD_NOTE = '程度的門檻由本站訂定。';
const SIMPLIFIED_NOTE =
  '傳統說法的成立條件由本站簡化，沒有配合身強身弱、用神與大運，可能和其他命理師不同。';
const COMPILED_NOTE = '這一項是本站整理的，不是古籍原文。';
/** 整份報告一起說時用這一句。 */
const SOME_COMPILED_NOTE = '有些依據是本站整理的，不是古籍原文。';
const HOUR_UNKNOWN_NOTE = '時辰不詳，補上時辰後結論可能改變。';
const YEAR_START_NOTE = '每一年從立春（約 2 月 4 日）開始。';

const UNDETERMINED = '資料不足，這一項無法判定。';
const REASONS: Names = {
  ...UNDETERMINED_REASON_LABELS,
  LIUNIAN_OUT_OF_RANGE: '不在命盤列出的流年之內',
};
/** 002 的原因都來自出生時間不夠準；超出流年範圍時，補時間也沒有用。 */
const MORE_PRECISE_TIME = '知道更準的出生時間後，可以重新排盤再看。';

// --- 每一條規則 ------------------------------------------------------------------------

/** 文字；有選項的規則依 `value` 取。 */
type Text = string | Names;

interface Rule {
  /** 傳統名稱；沒有時用白話。放進句子裡也要讀得順。 */
  readonly name: string;
  /** 有結論時的名稱。AI 看到整句結論，所以名稱要說出「沒有」或是哪一種，句子才接得上。 */
  readonly conclusionName?: Text;
  readonly natal?: Text;
  readonly year?: Text;
  /** 命盤有能緩和的十神時才顯示。 */
  readonly relief?: string;
}

const OFFICER_SEAL = '傳統上認為比較容易得到長輩、主管提攜，名聲也比較好。';
const KILLINGS_SEAL = '傳統上認為比較能把壓力變成職權與專業。';
const OFFICER_SEAL_YEAR = '傳統上認為這一年比較容易得到長輩、主管提攜。';
const KILLINGS_SEAL_YEAR = '傳統上認為這一年比較能把壓力變成職權與專業。';

const PARTNER_TRAITS: Names = {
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

const RULES: Readonly<Record<string, Rule>> = {
  'work.style': { name: '做事傾向' },
  'work.style.stable': {
    name: '在組織裡發展的傾向',
    natal: '傳統上認為比較適合制度清楚的組織，靠資歷與信用往上。',
  },
  'work.style.expert': {
    name: '靠專業做事的傾向',
    natal: '傳統上認為比較適合專業技術、接案或自由業。',
  },
  'work.style.lead': {
    name: '帶人與開創的傾向',
    natal: '傳統上認為比較適合帶人、管理或開創。',
  },
  'work.style.scholar': {
    name: '做研究的傾向',
    natal: '傳統上認為比較適合學術、研究，或靠專業建立權威。',
  },
  'work.style.partner': {
    name: '和人一起做的傾向',
    natal: '傳統上認為比較適合和人一起做、帶團隊。',
  },
  'work.style.none': {
    name: '做事傾向',
    conclusionName: '做事傾向不明顯',
    natal: '從命盤看不出明顯的做事傾向。',
  },
  'work.startup': {
    name: '創業傾向',
    conclusionName: { unclear: '創業傾向不明顯' },
    natal: {
      either: '本站依傳統說法整理：上班與自己做都可以，先在職試做。',
      either_careful: '本站依傳統說法整理：上班與自己做都可以，先在職試做；合夥與出資要小心。',
      self: '本站依傳統說法整理：比較適合自己做。',
      self_careful: '本站依傳統說法整理：可以自己做，合夥與出資要小心。',
      not_fund_first: '本站依傳統說法整理：比較不適合一開始就自己出資。',
      build_first: '本站依傳統說法整理：比較適合先在組織裡累積。',
      with_partners: '本站依傳統說法整理：比較適合找人一起做。',
      unclear: '從命盤看不出適不適合創業的明顯傾向。',
    },
  },
  'work.officer_seal': {
    name: '官印相生或殺印相生',
    conclusionName: { officer: '官印相生', killings: '殺印相生', both: '官印相生、殺印相生' },
    natal: {
      officer: OFFICER_SEAL,
      killings: KILLINGS_SEAL,
      both: OFFICER_SEAL + KILLINGS_SEAL,
    },
    year: {
      officer: OFFICER_SEAL_YEAR,
      killings: KILLINGS_SEAL_YEAR,
      both: OFFICER_SEAL_YEAR + KILLINGS_SEAL_YEAR,
    },
  },
  'work.hurting_officer': {
    name: '傷官見官',
    natal:
      '傳統上認為比較容易和主管或制度起衝突，話說得太直也容易惹上是非。做法：不同的意見先寫下來再私下談，重要的事留下書面紀錄。',
    year: '傳統上認為這一年比較容易和主管或制度不合。做法：重要的溝通留下紀錄，想離開時先談好下一步再提。',
    relief: '命盤同時有印或財，傳統上認為可以緩和：靠專業與資歷說話，或把衝突變成實際成果。',
  },
  'work.mixed_officer': {
    name: '官殺混雜',
    natal:
      '傳統上認為工作上比較容易有是非，或遇到兩邊要求不一樣的情形。做法：先確認誰有最後決定權，把分工寫清楚。',
  },
  'work.talent_blocked': {
    name: '梟神奪食',
    natal:
      '傳統上認為想法和才華比較不容易發揮，容易想得多、拿出來的少。做法：把目標拆小，固定拿出一個小成果給人看。',
    relief: '命盤同時有財，傳統上認為可以緩和：先做有人願意付錢的題目。',
  },
  'work.clash_month': {
    name: '月柱逢沖',
    year: '本站依傳統說法整理：這一年工作或生活環境比較容易變動。做法：提早更新履歷，留幾個月的生活費，重要的決定多給自己一點時間。',
  },
  'work.travel_horse': {
    name: '驛馬逢沖',
    year: '傳統上認為這一年比較容易搬遷、出國或調動職務。',
  },
  'money.output_wealth': {
    name: '食傷生財',
    natal: '傳統上認為手藝、專業或表達比較容易換成收入。',
    year: '傳統上認為這一年專業或作品比較容易換成收入。',
  },
  'money.peer_rob': {
    name: '比劫奪財',
    natal:
      '傳統上認為錢比較容易被分走，合夥或借貸也比較容易有糾紛。做法：合夥前先寫清楚出資與分潤，借錢給人以不影響自己的生活為限。',
    year: '傳統上認為這一年開銷和分錢的事比較多，合夥或借貸也比較容易有糾紛。做法：大筆支出先列預算，不替人作保。',
    relief: '命盤同時有食傷或官殺，傳統上認為可以緩和：靠專長換收入，或照規則分錢。',
  },
  'money.pattern': {
    name: '錢的型態',
    conclusionName: {
      steady: '錢偏穩定累積',
      swinging: '錢偏起伏',
      mixed: '錢的來源兩種都有',
      unclear: '錢的型態不明顯',
    },
    natal: {
      steady: '本站依傳統說法整理：錢比較偏穩定累積。',
      swinging: '本站依傳統說法整理：錢比較偏起伏、機會型。',
      mixed: '本站依傳統說法整理：錢的來源穩定型和機會型都有。',
      unclear: '從命盤看不出錢的明顯型態，這不表示會缺錢。',
    },
  },
  'love.day_combine': {
    name: '配偶宮逢合',
    natal: '本站依傳統說法整理：和伴侶比較容易親近、彼此牽引。',
    year: '本站依傳統說法整理：這一年比較容易靠近、有進展。',
  },
  'love.day_combine_mixed': {
    name: '配偶宮合中帶破',
    natal:
      '本站依傳統說法整理：彼此容易靠近，也比較容易互相牽制、留下疙瘩。做法：靠近的同時，把自己的界線說清楚。',
    year: '本站依傳統說法整理：這一年比較容易靠近，也比較容易互相牽制。做法：進展可以慢一點，先把期待說清楚。',
  },
  'love.day_clash': {
    name: '配偶宮逢沖',
    natal:
      '傳統上認為關係或居住比較容易起伏、變動。做法：遇到大的變動先談好時間與分工，吵起來時先停一下再談。',
    year: '傳統上認為這一年關係或居住比較容易變動。做法：搬家、分隔兩地這類安排先一起談好，小事不要累積。',
  },
  'love.day_friction': {
    name: '配偶宮逢刑害',
    natal:
      '傳統上認為相處時比較容易有摩擦，或有委屈沒說出口。做法：在意的事早一點說，一次只談一件。',
  },
  'love.partner_type': {
    name: '對象類型',
    conclusionName: '容易遇到的對象',
    natal: Object.fromEntries(
      Object.entries(PARTNER_TRAITS).map(([code, traits]) => [
        code,
        `本站依傳統說法整理：比較容易遇到或合得來的，是${traits}的人。`,
      ]),
    ),
  },
  'family.early_combine': {
    name: '年柱與月柱相合',
    natal: '本站依傳統說法整理：早年和家人比較親近。',
  },
  'family.child_combine': {
    name: '時柱逢合',
    natal: '本站依傳統說法整理：和孩子或晚輩比較親近。',
  },
  'family.combine_mixed': {
    name: '家庭宮位合中帶破',
    natal:
      '本站依傳統說法整理：和家人容易親近，也比較容易互相干涉。做法：幫忙之前先問對方需不需要。',
  },
  'family.early_clash': {
    name: '年柱與月柱相沖',
    natal:
      '傳統上認為早年的環境比較容易有變動，和父母相處的時間可能比較少。做法：現在可以固定聯絡，不必等對方先開口。',
  },
  'family.child_clash': {
    name: '時柱逢沖',
    natal:
      '傳統上認為和孩子或晚輩相處的時間可能比較少，需要多花心思。做法：固定留一段不談功課和工作的相處時間。',
  },
  'family.wealth_breaks_seal': {
    name: '財破印',
    natal:
      '傳統上認為早年的學習或家庭環境比較容易受影響，和母親或長輩的相處需要多花心思。做法：想學的東西現在補上，不必和別人比進度。',
  },
  'health.controlled': {
    name: '要多留意的部位',
    natal: {
      wood: '傳統上認為比較需要留意筋骨和肝膽，較容易有筋骨痠痛、關節不適。',
      fire: '傳統上認為比較需要留意心、眼睛和口舌，較容易有眼睛不適、口腔或喉嚨不適。',
      earth: '傳統上認為比較需要留意脾胃，較容易有消化不良、胃部不適、食慾不好。',
      metal: '傳統上認為比較需要留意肺和大腸，較容易有咳嗽、痰多、痔瘡。',
      water: '傳統上認為比較需要留意腎、膀胱和腰，較容易有泌尿不適、腰痠膝痛、怕冷。',
    },
  },
  'health.natal.none': {
    name: '要多留意的部位',
    conclusionName: '健康沒有明顯跡象',
    natal: '從命盤看不出特別需要留意的部位。',
  },
};

const HEALTH_LEVELS: Names = {
  clear: '命盤上這方面的跡象較明顯。',
  slight: '命盤上這方面的跡象略有一些。',
};
const NO_HEALTH_SIGN = 'health.natal.none';
/** 取代 `health.natal.none` 的句子，已經說明時辰不詳。 */
const NO_HEALTH_SIGN_YET = '目前看得到的柱沒有明顯跡象，補上時辰後可能改變。';

/** 整個主題的說明：命盤本身沒有、年份沒有，以及年份無法判定。 */
const TOPIC_NAMES: Names = { work: '工作', money: '金錢', love: '感情', family: '家庭' };
const TOPIC_RULES: Readonly<Record<string, (topic: string) => Rule>> = {
  'natal.none': (topic) => ({
    name: `${topic}在命盤上的傾向`,
    conclusionName: `命盤上${topic}沒有明顯的好壞`,
    natal: '從命盤本身看不出這方面有明顯的有利或不利。',
  }),
  'years.none': (topic) => ({
    name: `${topic}的年份依據`,
    conclusionName: `${topic}沒有年份依據`,
    natal: '接下來十年，沒有這方面的年份依據。',
  }),
  years: (topic) => ({ name: `${topic}的年份依據` }),
};
const CAUTION = /^(\w+)\.years\.caution$/;

function ruleOf(code: string): Rule | null {
  if (Object.hasOwn(RULES, code)) return RULES[code]!;
  const [topic = '', ...rest] = code.split('.');
  const name = nameIn(TOPIC_NAMES, topic);
  const kind = rest.join('.');
  return name && Object.hasOwn(TOPIC_RULES, kind) ? TOPIC_RULES[kind]!(name) : null;
}

function pick(text: Text | undefined, value: unknown): string | undefined {
  return typeof text === 'object' ? nameIn(text, String(value)) : text;
}

function chartOf({ candidate }: ExplainFact): string | null {
  return candidate === null ? null : (nameIn(CANDIDATES, candidate) ?? null);
}

// --- 一項依據 --------------------------------------------------------------------------

const DIRECTIONS: Names = { favorable: '有利', unfavorable: '不利', mixed: '好壞都有' };
/** 沒有這個標示，只看標題的人會把「配偶宮逢沖」當成命盤已經有的壞消息。 */
const UNKNOWN_DIRECTION = '無法判定';

/** 一項依據要說的話；沒有的部分是 null 或空清單。 */
export interface Finding {
  /** 無法判定與沒有說明的為 false。 */
  readonly hasConclusion: boolean;
  /** 候選命盤的哪一張。 */
  readonly chart: string | null;
  /** 例如「比劫奪財」；無法判定的可能有好幾項。 */
  readonly names: readonly string[];
  readonly years: readonly number[];
  /** 有利、不利、好壞都有或無法判定；類型說明沒有好壞，為 null。 */
  readonly direction: string | null;
  readonly statement: string;
  /** 做法，以「做法：」開頭。 */
  readonly advice: string | null;
  readonly relief: string | null;
  /** 健康的程度。 */
  readonly level: string | null;
  readonly notes: readonly string[];
  /** 依據在命盤的哪些位置。 */
  readonly places: readonly string[];
}

const FINDING_ID = /^(?:(?:before|after)\.)?signal\.(?:y(\d{4})\.)?(.+)$/;
const ADVICE = '做法：';

export function isFinding(id: string): boolean {
  return FINDING_ID.test(id);
}

function listOf(value: ExplainFact['params'][string] | undefined): readonly (string | number)[] {
  return Array.isArray(value) ? value : [];
}

/** 依據的代碼在命盤的哪裡，例如「月干」「日柱與時柱的六沖」；不認得時為空清單。 */
function placesOf(id: string): readonly string[] {
  const [kind, where = '', part = '', qi = ''] = id.replace(/^(?:before|after)\./, '').split('.');
  const pillar = nameIn(PILLAR_POSITION_LABELS, where);
  let place: string | undefined;
  if (kind === 'pillar' && pillar) {
    const short = pillar.slice(0, 1);
    const hidden = nameIn(QI_POSITION_LABELS, qi);
    if (part === 'stem') place = `${short}干`;
    if (part === 'branch') place = `${short}支`;
    if (part === 'hidden' && hidden) place = `${short}支${hidden}`;
  } else if (kind === 'relation') {
    const pillars = where.split('_').map((code) => nameIn(PILLAR_POSITION_LABELS, code));
    const relation = nameIn(RELATION_NAMES, part.toUpperCase());
    if (relation && !pillars.includes(undefined)) place = `${pillars.join('與')}的${relation}`;
  } else if (kind === 'shensha') {
    const shensha = nameIn(SHENSHA_LABELS, where);
    const at = nameIn(PILLAR_POSITION_LABELS, part);
    if (shensha && at) place = `${at}的${shensha}`;
  }
  return place ? [place] : [];
}

const NOTHING_MORE = {
  hasConclusion: false,
  years: [],
  direction: null,
  advice: null,
  relief: null,
  level: null,
  notes: [],
  places: [],
} as const;

/** 不認得的規則或選項為 null。 */
function describe(fact: ExplainFact): Finding | null {
  const { params } = fact;
  const [, year, code = ''] = FINDING_ID.exec(fact.id) ?? [];
  const chart = chartOf(fact);

  const cautioned = nameIn(TOPIC_NAMES, CAUTION.exec(code)?.[1] ?? '');
  const years = listOf(params.years).join('、');
  if (cautioned && years) {
    const statement = `從命盤看，接下來十年這方面比較需要留意的年份：${years} 年。想知道原因和做法，可以接著問。`;
    const names = [`${cautioned}要留意的年份`];
    return { ...NOTHING_MORE, hasConclusion: true, chart, names, statement };
  }

  const rule = ruleOf(code);
  if (!rule) return null;
  if (params.reason !== undefined) {
    const reason = nameIn(REASONS, String(params.reason));
    const canImprove = Object.hasOwn(UNDETERMINED_REASON_LABELS, String(params.reason));
    return {
      ...NOTHING_MORE,
      chart,
      names: [rule.name],
      direction: UNKNOWN_DIRECTION,
      statement: UNDETERMINED + (reason ? `原因：${reason}。` : ''),
      notes: canImprove ? [MORE_PRECISE_TIME] : [],
    };
  }

  const isPartial = params.partial === true;
  const text =
    code === NO_HEALTH_SIGN && isPartial
      ? NO_HEALTH_SIGN_YET
      : pick(year ? rule.year : rule.natal, params.value);
  if (!text) return null;
  const [statement = '', advice] = text.split(ADVICE);
  return {
    hasConclusion: true,
    chart,
    names: [pick(rule.conclusionName, params.value) ?? rule.name],
    years: year ? [Number(year)] : [],
    direction: nameIn(DIRECTIONS, String(params.direction)) ?? null,
    statement,
    advice: advice ? ADVICE + advice : null,
    relief: listOf(params.relief).length > 0 ? (rule.relief ?? null) : null,
    level: nameIn(HEALTH_LEVELS, String(params.level)) ?? null,
    notes: [
      ...(params.origin === 'compiled' ? [COMPILED_NOTE] : []),
      ...(isPartial && code !== NO_HEALTH_SIGN ? [HOUR_UNKNOWN_NOTE] : []),
    ],
    places: listOf(params.evidence).flatMap((item) => placesOf(String(item))),
  };
}

/** 後端比頁面新時才會出現；照樣列出，不讓使用者以為沒有這一項。 */
const NOT_DESCRIBED = '這一項的說明還沒準備好，請重新整理頁面再看。';

function describeAny(fact: ExplainFact): Finding {
  return (
    describe(fact) ?? {
      ...NOTHING_MORE,
      chart: chartOf(fact),
      names: ['命盤的另一項說明'],
      statement: NOT_DESCRIBED,
    }
  );
}

function union<T>(a: readonly T[], b: readonly T[]): readonly T[] {
  return [...new Set([...a, ...b])];
}

/** 相同的才寫成一句：同一項的多個年份，以及因為同一個原因而沒有結論的幾項。 */
function mergeKey(finding: Finding, index: number): string {
  const { hasConclusion, chart, names, years, statement } = finding;
  if (!hasConclusion) return [chart, statement].join('|');
  return years.length > 0 ? [chart, names, statement].join('|') : String(index);
}

/** 依後端的次序列出；同一項的多個年份合併成一句，列出所有年份（FR-038）。 */
export function findingsOf(facts: readonly ExplainFact[]): readonly Finding[] {
  const merged = new Map<string, Finding>();
  for (const [index, fact] of facts.entries()) {
    const finding = describeAny(fact);
    const key = mergeKey(finding, index);
    const first = merged.get(key);
    merged.set(
      key,
      first
        ? {
            ...first,
            names: union(first.names, finding.names),
            years: union(first.years, finding.years),
            notes: union(first.notes, finding.notes),
            places: union(first.places, finding.places),
          }
        : finding,
    );
  }
  return [...merged.values()];
}

function yearsOf({ years }: Finding): string {
  return years.length > 0 ? `${years.join('、')} 年的` : '';
}

/** 例如「交接前・2027、2029 年的比劫奪財」。 */
export function findingTitle(finding: Finding): string {
  const { chart, names } = finding;
  return `${chart ? `${chart}・` : ''}${yearsOf(finding)}${names.join('、')}`;
}

/** 依據的位置；年份依據是流年遇到命盤的這些位置。 */
export function placesText({ places, years }: Finding): string | null {
  if (places.length === 0) return null;
  return `依據：${years.length > 0 ? '流年遇到命盤的' : ''}${places.join('、')}。`;
}

/** 朗讀一項依據，內容和畫面上的說明相同。 */
export function spokenFinding(finding: Finding): string {
  const { direction, statement, advice, relief, level } = finding;
  const title = `${findingTitle(finding)}${direction ? `，${direction}` : ''}。`;
  return [title, statement, advice, relief, level].join('');
}

/**
 * AI 引用這一項時，句子裡的名稱與「命盤依據」的一行；不認得時為 null。
 *
 * 名稱可能本身就是一句話，在句子裡加引號才分得清楚，例如「依據是『錢偏穩定累積』」。
 */
export function citedFinding(
  fact: ExplainFact,
): { readonly name: string; readonly line: string } | null {
  const finding = describe(fact);
  if (!finding) return null;
  const { chart, names, direction, statement, notes } = finding;
  const name = `${yearsOf(finding)}「${names.join('、')}」`;
  const line = `${findingTitle({ ...finding, chart: null })}${direction ? `（${direction}）` : ''}：${statement}${notes.join('')}`;
  return chart ? { name: `${chart}的${name}`, line: `${chart}・${line}` } : { name, line };
}

/** 原本標在每一項依據上的說明，合起來各說一次（FR-035）。 */
export function collectedNotes(facts: readonly ExplainFact[]): readonly string[] {
  const notes = new Set(facts.flatMap((fact) => describe(fact)?.notes ?? []));
  return [
    ...(notes.has(COMPILED_NOTE) ? [SOME_COMPILED_NOTE] : []),
    ...(notes.has(HOUR_UNKNOWN_NOTE) ? [HOUR_UNKNOWN_NOTE] : []),
  ];
}

/** 用到的依據與名詞要附的固定說明（FR-028、FR-034、FR-035）。 */
export function fixedNotes(
  facts: readonly ExplainFact[],
  terms: readonly string[],
): readonly string[] {
  const findings = facts.filter(({ id }) => isFinding(id));
  const hasYears = findings.some(({ id }) => /signal\.y\d{4}\.|\.years\.caution$/.test(id));
  const hasShensha =
    terms.some((code) => code === 'shensha' || Object.hasOwn(SHENSHA_LABELS, code)) ||
    facts
      .flatMap(({ id, params }) => [id, ...listOf(params.evidence).map(String)])
      .some((id) => /^(?:(?:before|after)\.)?shensha\./.test(id));
  return [
    ...(findings.length > 0 ? [SIMPLIFIED_NOTE] : []),
    ...(hasYears ? [YEAR_START_NOTE] : []),
    ...(hasShensha ? [`${SHENSHA_NEUTRAL_NOTE}。`] : []),
  ];
}
