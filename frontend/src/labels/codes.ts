/**
 * 代碼 → 繁體中文名稱與說明（tasks T125；FR-055、FR-058、FR-061、FR-064、FR-065；R-16）。
 *
 * 每張表都是 `Record<代碼型別, string>`，代碼型別取自 `src/api/schema.gen.ts`：
 * 契約新增或刪除代碼時型別檢查即失敗。名稱依 data-model §1、001 data-model 與素材；
 * 前端只做對照，不做任何命盤計算。
 */
import type { components } from '../api/schema.gen';

type S = components['schemas'];
type Labels<T extends string> = Readonly<Record<T, string>>;
type Values<T> = Exclude<T, null>;

// --- 數字代碼（契約：天干甲=0、地支子=0、五行木=0 火=1 土=2 金=3 水=4） --------------

export const STEM_NAMES = ['甲', '乙', '丙', '丁', '戊', '己', '庚', '辛', '壬', '癸'] as const;
export const BRANCH_NAMES = [
  '子',
  '丑',
  '寅',
  '卯',
  '辰',
  '巳',
  '午',
  '未',
  '申',
  '酉',
  '戌',
  '亥',
] as const;
export const ELEMENT_NAMES = ['木', '火', '土', '金', '水'] as const;
/** 天干、地支固定的五行，索引同 `STEM_NAMES`、`BRANCH_NAMES`，值同 `ELEMENT_NAMES`。 */
export const STEM_ELEMENTS = [0, 0, 1, 1, 2, 2, 3, 3, 4, 4] as const;
export const BRANCH_ELEMENTS = [4, 2, 0, 0, 2, 1, 1, 2, 3, 3, 2, 4] as const;
/** 天干、地支固定的陰陽。地支不看本氣：子屬陽，本氣癸屬陰（research R-44）。 */
export const STEM_YIN_YANG: readonly S['YinYang'][] = [
  'yang',
  'yin',
  'yang',
  'yin',
  'yang',
  'yin',
  'yang',
  'yin',
  'yang',
  'yin',
];
export const BRANCH_YIN_YANG: readonly S['YinYang'][] = [
  'yang',
  'yin',
  'yang',
  'yin',
  'yang',
  'yin',
  'yang',
  'yin',
  'yang',
  'yin',
  'yang',
  'yin',
];
/** 生肖，索引為地支（data-model §2.33）。 */
export const ZODIAC_NAMES = [
  '鼠',
  '牛',
  '虎',
  '兔',
  '龍',
  '蛇',
  '馬',
  '羊',
  '猴',
  '雞',
  '狗',
  '豬',
] as const;
/** 星座，牡羊＝0（data-model §2.33）。 */
export const SUN_SIGN_NAMES = [
  '牡羊座',
  '金牛座',
  '雙子座',
  '巨蟹座',
  '獅子座',
  '處女座',
  '天秤座',
  '天蠍座',
  '射手座',
  '摩羯座',
  '水瓶座',
  '雙魚座',
] as const;

// --- 001 曆法層 ----------------------------------------------------------------------

export const OCCURRENCE_LABELS: Labels<S['Occurrence']> = {
  first: '較早的一次',
  second: '較晚的一次',
};

export const YEAR_BOUNDARY_LABELS: Labels<S['CalendarRuleSettings']['year_boundary']> = {
  lichun: '立春換年',
  lunar_new_year: '農曆正月初一換年',
};

export const LATE_ZI_DAY_LABELS: Labels<S['CalendarRuleSettings']['late_zi_day']> = {
  advance: '晚子時進一日',
  no_advance: '晚子時不進日',
};

export const LATE_ZI_HOUR_STEM_BASIS_LABELS: Labels<
  S['CalendarRuleSettings']['late_zi_hour_stem_basis']
> = {
  follow_day_pillar: '時干隨日柱日干',
  next_day: '時干依次日日干',
  original_day: '時干依當日日干',
};

export const TRUE_SOLAR_TIME_LABELS: Labels<S['CalendarRuleSettings']['true_solar_time']> = {
  off: '不採用真太陽時',
  on: '採用真太陽時',
};

export const LUNAR_TABLE_BASIS_LABELS: Labels<S['CalendarRuleSettings']['lunar_table_basis']> = {
  utc_plus_8: '東八區農曆曆表',
};

export const TIME_PRECISION_LABELS: Labels<S['TimeInput']['precision']> = {
  minute: '精確時刻',
  shichen: '只知時辰',
  unknown: '時辰不詳',
};

export const MOMENT_KIND_LABELS: Labels<S['NormalizedMoment']['kind']> = {
  instant: '單一時刻',
  window: '可能時段',
};

export const TST_NOT_APPLIED_REASON_LABELS: Labels<
  Values<S['TrueSolarTimeCorrection']['not_applied_reason']>
> = {
  PRECISION_INSUFFICIENT: '時間精度不足，未校正',
};

export const SOLAR_TERM_LABELS: Labels<S['SolarTermCode']> = {
  xiaohan: '小寒',
  dahan: '大寒',
  lichun: '立春',
  yushui: '雨水',
  jingzhe: '驚蟄',
  chunfen: '春分',
  qingming: '清明',
  guyu: '穀雨',
  lixia: '立夏',
  xiaoman: '小滿',
  mangzhong: '芒種',
  xiazhi: '夏至',
  xiaoshu: '小暑',
  dashu: '大暑',
  liqiu: '立秋',
  chushu: '處暑',
  bailu: '白露',
  qiufen: '秋分',
  hanlu: '寒露',
  shuangjiang: '霜降',
  lidong: '立冬',
  xiaoxue: '小雪',
  daxue: '大雪',
  dongzhi: '冬至',
};

export const SOLAR_TERM_KIND_LABELS: Labels<S['SolarTerm']['kind']> = {
  jie: '節',
  zhongqi: '中氣',
};

export const SHICHEN_LABELS: Labels<S['ShichenResult']['code']> = {
  late_zi: '晚子時',
  early_zi: '早子時',
  chou: '丑時',
  yin: '寅時',
  mao: '卯時',
  chen: '辰時',
  si: '巳時',
  wu: '午時',
  wei: '未時',
  shen: '申時',
  you: '酉時',
  xu: '戌時',
  hai: '亥時',
};

export const ZI_PART_LABELS: Labels<Values<S['ShichenResult']['zi_part']>> = {
  early: '午夜後（早子時）',
  late: '午夜前（晚子時）',
};

export const JUDGMENT_BASIS_LABELS: Labels<S['ShichenResult']['judgment_basis']> = {
  local_standard: '當地標準時間',
  true_solar_time: '真太陽時',
  local_standard_window: '當地標準時間時段',
};

export const TRANSITION_CONDITION_LABELS: Labels<S['CandidateSet']['condition']> = {
  before_transition: '交接前',
  after_transition: '交接後',
};

export const BOUNDARY_FLAG_LABELS: Labels<S['BoundaryFlag']['code']> = {
  NEAR_JIE_TRANSITION: '接近節氣交接',
  NEAR_SHICHEN_BOUNDARY: '接近時辰交界',
  LATE_ZI_HOUR: '晚子時',
  YEAR_BOUNDARY_DIFFERS: '兩種年界的年柱不同',
  DST_IN_EFFECT: '夏令時間',
  TRUE_SOLAR_TIME_SENSITIVE: '真太陽時會改變結果',
  LEAP_MONTH: '閏月',
  LOCAL_LUNAR_TABLE_MAY_DIFFER: '當地農曆曆表可能不同',
};

/** 邊界旗標說明（FR-061）。 */
export const BOUNDARY_FLAG_DESCRIPTIONS: Labels<S['BoundaryFlag']['code']> = {
  NEAR_JIE_TRANSITION:
    '出生時刻接近「節」的交接，月柱可能因時刻誤差而不同；交接為立春時年柱也可能不同。',
  NEAR_SHICHEN_BOUNDARY:
    '排盤用的時間靠近兩個時辰的交界。如果確定出生時間沒有記錯，就不用理會；如果只記得大概，時柱可能不同，午夜前後出生的話，日柱也可能不同。',
  LATE_ZI_HOUR: '出生於 23:00 至 24:00 的晚子時，日柱與時柱依晚子時設定而定。',
  YEAR_BOUNDARY_DIFFERS: '以立春換年與以農曆正月初一換年，得到的年柱不同。',
  DST_IN_EFFECT: '出生時刻處於夏令時間，已換回當地標準時間計算。',
  TRUE_SOLAR_TIME_SENSITIVE: '是否採用真太陽時，會使時辰、日期或日柱不同。',
  LEAP_MONTH: '農曆日期為閏月。',
  LOCAL_LUNAR_TABLE_MAY_DIFFER:
    '出生地有自己的農曆曆表傳統；本結果採東八區曆表，農曆日期可能與當地曆書不同。',
};

/** 採用太陽時間時的 `NEAR_SHICHEN_BOUNDARY` 說明：出生時間確定，經度的誤差仍可能改變時柱（R-26）。 */
export const NEAR_SHICHEN_SOLAR_DESCRIPTION =
  '換算後的太陽時間靠近兩個時辰的交界。出生時間或出生地經度差一點，時柱就可能不同；換算後在午夜前後的話，日柱也可能不同。從縣市帶入的經度只是代表值，可在「想和其他網站對照？」的第一題改成出生地的經度。';

export const LIMITATION_LABELS: Labels<S['Limitation']['code']> = {
  HOUR_UNKNOWN: '時辰不詳',
  MINUTE_UNKNOWN: '只知時辰',
  LATE_ZI_ADVANCE_POSSIBLE: '可能為晚子時進日',
  TRANSITION_WITHIN_WINDOW: '可能時段內有節氣交接',
  TRUE_SOLAR_TIME_NOT_APPLIED: '未套用真太陽時',
  HOUR_AMBIGUOUS_UNDER_DST: '夏令時間使時辰不唯一',
  DATE_AMBIGUOUS_UNDER_DST: '夏令時間使日期不唯一',
  HISTORICAL_TZ_DATA_BASIS: '依歷史時區資料',
};

/** 限制說明（FR-061）。 */
export const LIMITATION_DESCRIPTIONS: Labels<S['Limitation']['code']> = {
  HOUR_UNKNOWN: '不知出生時辰，時柱與依賴時柱的欄位無法判定。',
  MINUTE_UNKNOWN: '只知出生時辰、不知確切分鐘，依時辰內的可能時段計算。',
  LATE_ZI_ADVANCE_POSSIBLE: '若實際出生於當日晚子時，日柱將進為次日。',
  TRANSITION_WITHIN_WINDOW: '可能的出生時段跨過「節」的交接，年柱或月柱有兩種候選。',
  TRUE_SOLAR_TIME_NOT_APPLIED: '缺少精確分鐘，未做真太陽時校正。',
  HOUR_AMBIGUOUS_UNDER_DST: '換回當地標準時間後跨兩個時辰，時柱無法唯一判定。',
  DATE_AMBIGUOUS_UNDER_DST: '換回當地標準時間後日期不唯一，相關欄位無法判定。',
  HISTORICAL_TZ_DATA_BASIS: '依時區資料庫的歷史紀錄還原當時的時區與夏令時間。',
};

export const LUNAR_MONTH_SOURCE_LABELS: Labels<Values<S['Evidence']['lunar_month_source']>> = {
  astronomical: '天文推算',
  authority_override: '依官方曆書校正',
};

export const INPUT_CALENDAR_LABELS: Labels<S['CalendarResult']['input_calendar']> = {
  gregorian: '國曆',
  lunar: '農曆',
};

/** 資料等級的短名，寫在基本資料的標題列。 */
export const DATA_QUALITY_GRADE_NAMES: Labels<S['CalendarResult']['data_quality_grade']> = {
  A: '精確時刻',
  B: '只知時辰',
  C: '時辰不詳',
  D: '農曆日期、時辰不詳',
};

export const DATA_QUALITY_GRADE_LABELS: Labels<S['CalendarResult']['data_quality_grade']> = {
  A: `資料等級 A（${DATA_QUALITY_GRADE_NAMES.A}）`,
  B: `資料等級 B（${DATA_QUALITY_GRADE_NAMES.B}）`,
  C: `資料等級 C（${DATA_QUALITY_GRADE_NAMES.C}）`,
  D: `資料等級 D（${DATA_QUALITY_GRADE_NAMES.D}）`,
};

// --- 002 八字層（data-model §1） ------------------------------------------------------

export const PILLAR_POSITION_LABELS: Labels<S['PillarPosition']> = {
  year: '年柱',
  month: '月柱',
  day: '日柱',
  hour: '時柱',
};

/** 一柱的天干。 */
export const STEM_POSITION_LABELS: Labels<S['PillarPosition']> = {
  year: '年干',
  month: '月干',
  day: '日干',
  hour: '時干',
};

/** 一柱的地支。 */
export const BRANCH_POSITION_LABELS: Labels<S['PillarPosition']> = {
  year: '年支',
  month: '月支',
  day: '日支',
  hour: '時支',
};

export const YIN_YANG_LABELS: Labels<S['YinYang']> = { yang: '陽', yin: '陰' };

export const GENDER_LABELS: Labels<S['Gender']> = {
  male: '男（乾造）',
  female: '女（坤造）',
};

export const TEN_GOD_LABELS: Labels<S['TenGod']> = {
  bijian: '比肩',
  jiecai: '劫財',
  shishen: '食神',
  shangguan: '傷官',
  piancai: '偏財',
  zhengcai: '正財',
  qisha: '七殺',
  zhengguan: '正官',
  pianyin: '偏印',
  zhengyin: '正印',
};

/** FR-094：僅將後端的月令狀態與十神換成顯示分組。通根另取 day_master_roots。 */
export const SUPPORT_MONTH: Labels<S['SeasonalState']> = {
  wang: '幫',
  xiang: '幫',
  xiu: '不幫',
  qiu: '不幫',
  si: '不幫',
};

export const SUPPORT_GROUP = {
  bijian: 'peer',
  jiecai: 'peer',
  zhengyin: 'resource',
  pianyin: 'resource',
  shishen: 'other',
  shangguan: 'other',
  piancai: 'other',
  zhengcai: 'other',
  qisha: 'other',
  zhengguan: 'other',
} as const satisfies Record<S['TenGod'], 'peer' | 'resource' | 'other'>;

export const STEM_TEN_GOD_LABELS: Labels<S['StemTenGod']> = {
  ...TEN_GOD_LABELS,
  day_master: '日主',
};

export const TEN_GOD_GROUP_LABELS: Labels<S['TenGodGroup']> = {
  same: '比劫',
  output: '食傷',
  wealth: '財',
  officer: '官殺',
  resource: '印',
};

export const QI_POSITION_LABELS: Labels<S['QiPosition']> = {
  zhuanqi: '專氣（本氣）',
  benqi: '本氣',
  zhongqi: '中氣',
  yuqi: '餘氣',
};

export const GROWTH_STAGE_LABELS: Labels<S['GrowthStage']> = {
  changsheng: '長生',
  muyu: '沐浴',
  guandai: '冠帶',
  linguan: '臨官',
  diwang: '帝旺',
  shuai: '衰',
  bing: '病',
  si: '死',
  mu: '墓',
  jue: '絕',
  tai: '胎',
  yang: '養',
};

/** 五行在出生月份的狀態（data-model §2.34）。 */
export const SEASONAL_STATE_LABELS: Labels<S['SeasonalState']> = {
  wang: '旺',
  xiang: '相',
  xiu: '休',
  qiu: '囚',
  si: '死',
};

export const NAYIN_LABELS: Labels<S['NayinCode']> = {
  hai_zhong_jin: '海中金',
  lu_zhong_huo: '爐中火',
  da_lin_mu: '大林木',
  lu_pang_tu: '路旁土',
  jian_feng_jin: '劍鋒金',
  shan_tou_huo: '山頭火',
  jian_xia_shui: '澗下水',
  cheng_tou_tu: '城頭土',
  bai_la_jin: '白蠟金',
  yang_liu_mu: '楊柳木',
  quan_zhong_shui: '泉中水',
  wu_shang_tu: '屋上土',
  pi_li_huo: '霹靂火',
  song_bai_mu: '松柏木',
  chang_liu_shui: '長流水',
  sha_zhong_jin: '沙中金',
  shan_xia_huo: '山下火',
  ping_di_mu: '平地木',
  bi_shang_tu: '壁上土',
  jin_bo_jin: '金箔金',
  fu_deng_huo: '覆燈火',
  tian_he_shui: '天河水',
  da_yi_tu: '大驛土',
  chai_chuan_jin: '釵釧金',
  sang_zhe_mu: '桑柘木',
  da_xi_shui: '大溪水',
  sha_zhong_tu: '沙中土',
  tian_shang_huo: '天上火',
  shi_liu_mu: '石榴木',
  da_hai_shui: '大海水',
};

export const RELATION_TYPE_LABELS: Labels<S['RelationType']> = {
  STEM_COMBINATION: '天干五合',
  STEM_CLASH: '天干相沖',
  BRANCH_SIX_COMBINATION: '地支六合',
  BRANCH_THREE_HARMONY: '三合局',
  BRANCH_THREE_MEETING: '三會局',
  BRANCH_SHENG_HALF_HARMONY: '生半合',
  BRANCH_MU_HALF_HARMONY: '墓半合',
  BRANCH_ARCH_HARMONY: '拱合',
  BRANCH_CLASH: '六沖',
  BRANCH_HARM: '六害',
  BRANCH_PUNISHMENT_PAIR: '三刑（兩兩）',
  BRANCH_PUNISHMENT_FULL: '三刑（整組）',
  BRANCH_ZI_MAO_PUNISHMENT: '子卯刑',
  BRANCH_SELF_PUNISHMENT: '自刑',
  BRANCH_DESTRUCTION: '六破',
};

const JU_TYPE_LABELS: Labels<'BRANCH_THREE_HARMONY' | 'BRANCH_THREE_MEETING'> = {
  BRANCH_THREE_HARMONY: RELATION_TYPE_LABELS.BRANCH_THREE_HARMONY,
  BRANCH_THREE_MEETING: RELATION_TYPE_LABELS.BRANCH_THREE_MEETING,
};

export const TRANSFORMATION_STATUS_LABELS: Labels<S['TransformationStatus']> = {
  NOT_DETERMINED_IN_THIS_RULE_VERSION: '本規則版本不判定是否成化',
};

export const FUYIN_TYPE_LABELS: Labels<S['FuyinType']> = {
  NATAL_FUYIN: '原局伏吟',
  BRANCH_FUYIN: '支伏吟',
};

export const SHENSHA_LABELS: Labels<S['ShenshaCode']> = {
  tianyi_guiren: '天乙貴人',
  wenchang_guiren: '文昌貴人',
  lushen: '祿神',
  yangren: '羊刃',
  jinyu: '金輿',
  guoyin_guiren: '國印貴人',
  yima: '驛馬',
  taohua: '桃花（咸池）',
  huagai: '華蓋',
  jiangxing: '將星',
  jiesha: '劫煞',
  wangshen: '亡神',
  hongluan: '紅鸞',
  tianxi: '天喜',
  guchen: '孤辰',
  guasu: '寡宿',
  tiande_guiren: '天德貴人',
  yuede_guiren: '月德貴人',
  tianyi_doctor: '天醫',
  kuigang: '魁罡',
  xuetang: '學堂',
  ciguan: '詞館',
  yinyang_chacuo: '陰陽差錯',
  shie_dabai: '十惡大敗',
  liuxia: '流霞',
  xueren: '血刃',
  sangmen: '喪門',
  diaoke: '弔客',
  pima: '披麻',
  tongzi_sha: '童子煞',
  fuxing_guiren: '福星貴人',
  dexiu_guiren: '德秀貴人',
  feiren: '飛刃',
  taiji_guiren: '太極貴人',
  liujia_kongwang: '六甲空亡',
  hongyan_sha: '紅艷煞',
  tianguan_guiren: '天官貴人',
  bazhuan_ri: '八專日',
  goujiao_sha: '勾絞煞',
  liue: '六厄',
  zaisha: '災煞',
};

/** 每項神煞固定附的中性說明（FR-065、SC-021）。 */
export const SHENSHA_NEUTRAL_NOTE = '傳統象徵說法，僅供文化參考';

export const SHENSHA_SET_LABELS: Labels<S['ShenshaSet']> = {
  core: '只列常用的',
  extended: '多列一些',
};

export const SHENSHA_BASIS_LABELS: Labels<S['ShenshaBasis']> = {
  day_stem: '以日干查',
  year_branch: '以年支查',
  day_branch: '以日支查',
  month_branch: '以月支查',
  day_pillar: '看日柱',
  year_nayin: '以年柱納音查',
  month_season: '以月令季節查',
  year_stem: '以年干查',
};

export const SOURCE_GROUP_LABELS: Labels<S['SourceGroup']> = {
  year_branch_group: '年支組',
  day_branch_group: '日支組',
  year_stem_group: '年干組',
  day_stem_group: '日干組',
};

export const SHENSHA_METHOD_VERSION_LABELS: Labels<S['ShenshaMethodVersion']> = {
  ziping: '子平本',
  whole_pillar: '整柱本',
  nayin: '納音本',
  month_branch_common: '月支通行版',
  year_branch_xingxue: '年支版（《星學大成》卷三）',
};

/** 神煞口徑註記，以中性文字呈現（FR-065；data-model §1.8）。 */
export const SHENSHA_NOTE_LABELS: Labels<S['ShenshaNoteCode']> = {
  LIUXIA_XIN_SIKU_YIN: '辛日採卯，四庫本作寅（版本差異）',
  XUEREN_QIANJIN_BLOOD_TABOO: '源自《千金要方》血忌表',
  XUEREN_XINGXUE_DAQUAN_VOL3: '出自《星學大成》卷三；查其餘三柱為本系統口徑，原書論行限',
  PIMA_NO_CLASSICAL_SOURCE: '未見古籍出處',
  TONGZI_FOLK_NO_CLASSICAL_SOURCE: '民間說法，未見古籍出處',
  FUXING_MAO_COMMON_TABLE: '歌訣只有丑，卯是通行表加上的。',
  HONGYAN_YI_ALT_SHEN: '乙日另有一說是申。',
  TIANGUAN_CLASSICAL_TABLE: '依《五行精紀》的歌訣；部分網站用的是另一個地支。',
  TIANGUAN_WU_ALT_CHOU: '戊取卯；《五行精紀》的歌訣寫丑，部分網站寫戌。',
};

export const GEJU_NAME_LABELS: Labels<S['GejuName']> = {
  jianlu_ge: '建祿格',
  yueren_ge: '月刃格',
  yuejie_ge: '月劫格',
  zaqi_ge: '雜氣格',
  zhengguan_ge: '正官格',
  qisha_ge: '七殺格',
  zhengcai_ge: '正財格',
  piancai_ge: '偏財格',
  zhengyin_ge: '正印格',
  pianyin_ge: '偏印格',
  shishen_ge: '食神格',
  shangguan_ge: '傷官格',
};

export const GEJU_CATEGORY_LABELS: Labels<S['GejuCategory']> = {
  JIANLU_YUEJIE: '建祿月劫',
};

export const GEJU_EXCEPTION_LABELS: Labels<S['GejuExceptionCode']> = {
  JIANLU_OVER_RESOURCE_WU_SI_JI_WU: '戊日巳月、己日午月定建祿格，先於印格',
  JI_SI_ZHENGYIN: '己日巳月走正印格，不入月劫',
  EARTH_DM_ZAQI_PRIORITY: '土日主雜氣月：透干、會支優先',
  EARTH_DM_NO_TRANSPARENT_NO_MEETING_YUEJIE: '土日主雜氣月無透無會，定月劫格',
  TRANSPARENT_STEM_RULE: '月令本氣不透，以透出者取格',
  BIJIE_TRANSPARENT_NOT_USED: '透出的中氣或餘氣為比劫，不據以取格',
  ZHONG_YU_BOTH_TRANSPARENT: '中氣、餘氣都透出，兩者並列',
};

export const CONG_TYPE_LABELS: Labels<S['CongType']> = {
  cong_cai: '從財',
  cong_guansha: '從官殺',
  cong_shishang: '從食傷',
};

export const CONG_LABEL_LABELS: Labels<S['CongLabel']> = {
  true_cong_candidate: '真從候選',
  false_cong_candidate: '假從候選',
  not_cong: '不入從',
};

export const HUAQI_LABEL_LABELS: Labels<S['HuaqiLabel']> = {
  true_hua_candidate: '真化候選',
  false_hua: '假化',
  combined_not_transformed: '合而不化',
};

export const GATE_STATE_LABELS: Labels<S['GateState']> = {
  pass: '通過',
  fail: '未通過',
  not_checked: '未檢查',
  undeterminable: '無法判定',
};

/**
 * 閘門名稱（contracts/ui-content.md §10）。不寫門檻數字；只看年、日、時支的寫出範圍，才不會和
 * 「日主與通根」列出的月支強根矛盾（research R-44）。
 */
export const CONG_GATE_LABELS: Readonly<Record<keyof S['CongGates'], string>> = {
  a: '日主在年、日、時支無本氣根，也無祿刃根',
  b: '所從得月令或成局',
  c: '所從透干或成局',
  d: '無透干且根達門檻的印比',
  e: '所從五行分達門檻',
  f: '所從占比達門檻',
  g: '年、日、時支的扶助分不超過門檻',
};

export const HUAQI_GATE_LABELS: Readonly<Record<keyof S['HuaqiGates'], string>> = {
  1: '緊貼五合',
  2: '化神得令或成局',
  3: '化神有引',
  4: '化神通根達門檻',
  '5a': '日主在年、日、時支的根合計不超過門檻，也無祿刃根',
  '5b': '化神五行分達門檻',
  6: '無剋化神之字',
  7: '無緊貼爭合妒合',
};

export const MAIN_STATUS_LABELS: Labels<S['MainStatus']> = {
  single: '單一所從',
  main: '主從已定（此筆為主）',
  undetermined_main: '主從未定（逐筆並列）',
};

export const YINBI_CONDITION_LABELS: Labels<S['YinbiCondition']> = {
  c1: '(1) 緊貼',
  c2: '(2) 化神得令或成局',
  c3: '(3) 化神有引',
  c4: '(4) 化神通根',
  c5a: '(5a) 印比合干本身無強根',
  c5b: '(5b) 化神五行分',
  c6: '(6) 無剋化神之字',
  c7: '(7) 無緊貼爭合妒合',
  c7_root_not_disturbed: '(7) 子項：根未受擾',
};

export const PAIRING_GRADE_LABELS: Labels<S['PairingGrade']> = {
  combined_not_transformed_separated: '合而不化（隔位）',
  contested_combination: '爭合妒合',
  combined_not_transformed_no_season: '合而不化（不得令、不成局）',
  combination_bound: '合絆',
  false_transformation: '假化',
  transformation_success: '合化成功',
  undeterminable: '無法判定',
};

export const CONDITION_SOURCE_LABELS: Labels<S['ConditionSource']> = {
  PRODUCT_DEFINED: '本系統定義',
  CLASSICAL_CORE_GATE: '古籍核心條件',
  MODERN_TEXTBOOK: '現代教材',
  CLASSICAL_PRINCIPLE_PRODUCT_QUANTIFIED: '古籍原則、本系統量化',
};

export const YINBI_ROOT_SOURCE_LABELS: Labels<S['YinbiRootSource']> = {
  raw: '原始印比透根',
  after_combination: '合化後印比透根',
};

export const STRONG_ROOT_KIND_LABELS: Labels<S['StrongRootKind']> = {
  benqi: '本氣根',
  lu: '祿根',
  yang_ren: '羊刃根',
};

export const ROOT_STRENGTH_LABELS: Labels<S['RootStrength']> = {
  strong: '強根',
  weak: '弱根',
};

export const DAYUN_DIRECTION_LABELS: Labels<S['DayunDirection']> = {
  forward: '順行',
  backward: '逆行',
};

export const QIYUN_CONVERSION_LABELS: Labels<S['QiyunConversion']> = {
  minute: '分鐘法',
  shichen: '時辰法',
};

/** 空格不斷行，窄欄才不會斷成「第 10／步大運」。 */
const TENTH_STEP = '第\u00a010\u00a0步大運';

export const ATTRIBUTION_KIND_LABELS: Labels<S['AttributionKind']> = {
  dayun: '大運',
  childhood: '童限',
  out_of_range: `已超出${TENTH_STEP}`,
};

export const SEGMENT_STATUS_LABELS: Labels<S['SegmentStatus']> = {
  determined: '歸屬確定',
  undetermined: '歸屬未定',
};

export const SEGMENT_CONDITION_LABELS: Labels<S['SegmentCondition']> = {
  not_yet_changed: '若尚未交運',
  already_changed: '若已交運',
};

export const BOUNDARY_KIND_LABELS: Labels<S['BoundaryKind']> = {
  jiaoyun: '交運',
  dayun_end: `${TENTH_STEP}結束`,
};

/** 歸屬未定段：會改變結果的時刻（FR-035）。 */
export const BOUNDARY_MOMENT_LABELS: Labels<S['BoundaryKind']> = {
  jiaoyun: '實際交運時刻',
  dayun_end: `${TENTH_STEP}的實際結束時刻`,
};

/** 歸屬未定段兩種可能的條件；第 10 步結束不是交運，寫法分開。 */
export const BOUNDARY_CONDITION_LABELS: Readonly<
  Record<S['BoundaryKind'], Labels<S['SegmentCondition']>>
> = {
  jiaoyun: SEGMENT_CONDITION_LABELS,
  dayun_end: {
    not_yet_changed: `若${TENTH_STEP}尚未結束`,
    already_changed: `若${TENTH_STEP}已結束`,
  },
};

export const EVENT_TYPE_LABELS: Labels<S['EventType']> = {
  STEM_COMBINATION: RELATION_TYPE_LABELS.STEM_COMBINATION,
  STEM_CLASH: RELATION_TYPE_LABELS.STEM_CLASH,
  BRANCH_SIX_COMBINATION: RELATION_TYPE_LABELS.BRANCH_SIX_COMBINATION,
  BRANCH_SHENG_HALF_HARMONY: RELATION_TYPE_LABELS.BRANCH_SHENG_HALF_HARMONY,
  BRANCH_MU_HALF_HARMONY: RELATION_TYPE_LABELS.BRANCH_MU_HALF_HARMONY,
  BRANCH_CLASH: RELATION_TYPE_LABELS.BRANCH_CLASH,
  BRANCH_HARM: RELATION_TYPE_LABELS.BRANCH_HARM,
  BRANCH_PUNISHMENT_PAIR: RELATION_TYPE_LABELS.BRANCH_PUNISHMENT_PAIR,
  BRANCH_PUNISHMENT_FULL: RELATION_TYPE_LABELS.BRANCH_PUNISHMENT_FULL,
  BRANCH_ZI_MAO_PUNISHMENT: RELATION_TYPE_LABELS.BRANCH_ZI_MAO_PUNISHMENT,
  BRANCH_SELF_PUNISHMENT: RELATION_TYPE_LABELS.BRANCH_SELF_PUNISHMENT,
  BRANCH_DESTRUCTION: RELATION_TYPE_LABELS.BRANCH_DESTRUCTION,
  COMPLETES_THREE_HARMONY: '與原局兩支補成三合局',
  COMPLETES_THREE_MEETING: '與原局兩支補成三會局',
  ARCH_FILLED: '拱合填實',
  XINGYUN_FUYIN: '行運伏吟',
  FANYIN: '反吟',
  SUI_KE_RI: '天剋地沖（歲剋日）',
  RI_KE_SUI: '天剋地沖（日剋歲）',
  SUIYUN_BINGLIN: '歲運並臨',
};

export const EVENT_TARGET_KIND_LABELS: Labels<S['EventTargetKind']> = {
  natal_pillar: '原局',
  dayun_step: '當步大運',
};

/** 輔助干支的推算規則（data-model §2.30）。 */
export const AUXILIARY_PILLAR_RULE_LABELS: Labels<S['AuxiliaryPillarRule']> = {
  TAI_YUAN_MONTH_STEM1_BRANCH3: '胎元：月干進一位、月支進三位',
  TAI_XI_DAY_COMBINATION: '胎息：日柱的天干五合與地支六合',
  MING_GONG_ZHONGQI: '命宮：以中氣換月',
  SHEN_GONG_MODERN_ZHONGQI: '身宮今法：以中氣換月',
  SHEN_GONG_CLASSICAL_OPPOSITE: '身宮古法：《淵海子平》，沿用命宮的換月',
};

/** 空亡的兩種基準，依顯示次序。 */
export const XUN_ORDER: readonly (keyof S['VoidResult'])[] = ['day_xun', 'year_xun'];
export const XUN_LABELS: Labels<keyof S['VoidResult']> = { day_xun: '日旬', year_xun: '年旬' };

/** 不可判定原因（data-model §1.15）。 */
export const UNDETERMINED_REASON_LABELS: Labels<S['UndeterminedReason']> = {
  HOUR_PILLAR_UNDETERMINED: '時柱無法判定',
  DAY_PILLAR_UNDETERMINED: '日柱無法判定，連帶日主無法判定',
  YEAR_PILLAR_UNDETERMINED: '採用年界下的年柱無法判定',
  DIRECTION_UNDETERMINED: '大運方向無法判定',
  JIE_UNDETERMINED: '起運所需的「節」無法判定',
  JIAOYUN_INSTANT_NOT_UNIQUE: '交運時刻只知區間',
  DAYUN_END_NOT_UNIQUE: `${TENTH_STEP}的結束時刻只知區間`,
  LICHUN_YEAR_UNDETERMINED: '出生所屬的立春年不唯一',
  ZHONGQI_WITHIN_WINDOW: '可能時段內遇到中氣交接',
  COMMANDER_BOUNDARY_WITHIN_WINDOW: '可能時段內換了司令',
};

export const PARTIAL_BASIS_LABELS: Labels<S['PartialBasis']> = {
  WITHOUT_HOUR_PILLAR: '部分判定：未含時柱',
  WITHOUT_DAY_MASTER: '部分判定：日主無法判定',
  WITHOUT_YEAR_PILLAR: '部分判定：未含年柱',
};

/** 部分判定的連帶影響（FR-037、FR-060）。 */
export const PARTIAL_BASIS_DESCRIPTIONS: Labels<S['PartialBasis']> = {
  WITHOUT_HOUR_PILLAR: '依賴時柱的欄位也一併無法判定；沒有假設任何時辰。',
  WITHOUT_DAY_MASTER: '依賴日主的十神、長生、通根與格局也一併無法判定。',
  WITHOUT_YEAR_PILLAR: '大運方向要看年干，所以大運與流年也一併無法判定。',
};

/** 固定提示文案（FR-049、FR-064）。 */
export const NOTICE_LABELS: Labels<S['NoticeCode']> = {
  TRADITIONAL_CULTURE_REFERENCE: '傳統命理僅供文化參考與自我探索，結果為傾向而非斷言',
};

/** 標示代碼（data-model §1.17）。 */
export const LABEL_CODE_LABELS: Labels<S['LabelCode']> = {
  TRADITIONAL_TERM: '傳統說法',
  QUANTITATIVE_AID: '量化輔助',
  GATE_EVIDENCE: '閘門證據值',
  CANDIDATE_NOT_CONCLUSION: '候選、非定論',
};

export const AGE_NOTE_LABELS: Labels<S['AgeNoteCode']> = {
  VIRTUAL_AGE_BY_GREGORIAN_YEAR: '虛歲以西元年計，與農曆正月初一換歲可能相差',
  WHOLE_YEAR_SHORTHAND: '整歲簡法，只作標籤',
};

export const CHILDHOOD_GANZHI_LABELS: Labels<S['ChildhoodGanzhiCode']> = {
  CHILDHOOD: '童限',
};

export const CONFIDENCE_LABELS: Labels<S['Confidence']> = {
  normal: '一般',
  low: '暫定（低信心）',
};

export const RESULT_KIND_LABELS: Labels<S['ResultKind']> = {
  chart: '命盤',
  candidates: '兩張候選命盤',
};

export const MEMBER_KIND_LABELS: Labels<S['Member']['kind']> = {
  stem: '天干',
  branch: '地支',
};

export const LU_REN_JIE_LABELS: Labels<Values<S['MonthOrderBasis']['lu_ren_jie_position']>> = {
  lu: '祿',
  ren: '刃',
  jie: '劫',
};

export const MONTH_ORDER_KIND_LABELS: Labels<S['MonthOrderGeju']['kind']> = {
  named: '月令格局',
  zaqi: '雜氣月',
};

export const ZAQI_GROUND_KIND_LABELS: Labels<S['ZaqiGround']['kind']> = {
  transparent: '透干',
  meeting: '會支成局',
};

export const YINBI_GROUP_LABELS: Labels<S['YinbiRoot']['ten_god_group']> = {
  same: '比劫',
  resource: '印',
};

// --- 八字層與曆法層設定（data-model §1.18；001 CalendarRuleSettings） ---------------

type BaziSettings = S['BaziRuleSettings'];
type CalendarSettings = S['CalendarRuleSettings'];

/** 設定名稱（版本摘要、流派細項用）。 */
export const BAZI_SETTING_NAMES: Labels<keyof BaziSettings> = {
  earth_growth: '土的長生',
  yangren_method: '羊刃取法（神煞標籤）',
  hidden_stem_order: '藏干順序',
  shensha_self_seat: '神煞落在本柱',
  sanhe_shensha_basis: '三合系神煞基準',
  wu_wei_combination: '午未合化',
  qiyun_conversion: '起運折算法',
  qiyun_display: '起運顯示',
  shensha_set: '神煞集合',
  xuetang_method: '學堂查法',
  tongzi_sha: '童子煞',
  xueren_method: '血刃查法',
  tiande_zhongyue: '天德四仲月取法',
  xiaoyun: '小運',
  fuyin_scope: '伏吟範圍',
  palace_month_change: '命宮身宮換月',
  tai_yuan_method: '胎元算法',
  zodiac_year_boundary: '生肖換年',
  seasonal_earth_months: '辰未戌丑月',
  month_commander_method: '司令',
};

export const CALENDAR_SETTING_NAMES: Labels<keyof CalendarSettings> = {
  year_boundary: '年界',
  late_zi_day: '晚子時換日',
  late_zi_hour_stem_basis: '晚子時時干',
  true_solar_time: '真太陽時',
  lunar_table_basis: '農曆曆表',
};

export const BAZI_SETTING_VALUE_LABELS: {
  readonly [K in keyof BaziSettings]: Labels<BaziSettings[K]>;
} = {
  earth_growth: { fire_earth: '火土同宮', water_earth: '水土同宮' },
  yangren_method: { lu_next: '祿前一位', diwang: '帝旺說', yang_stem_only: '僅陽干' },
  hidden_stem_order: { software: '軟體版（巳藏丙庚戊）', book: '書本版（巳藏丙戊庚）' },
  shensha_self_seat: { exclude_with_flag: '排除基準柱，另外標示', include: '計入命中' },
  sanhe_shensha_basis: { year_and_day: '年支與日支', year_only: '只看年支', day_only: '只看日支' },
  wu_wei_combination: { earth: '化土', fire: '化火' },
  qiyun_conversion: QIYUN_CONVERSION_LABELS,
  qiyun_display: {
    exact_with_virtual_age: '精確實歲＋虛歲區間',
    with_whole_year_shorthand: '另附整歲簡法標籤',
  },
  shensha_set: SHENSHA_SET_LABELS,
  xuetang_method: { ziping: '子平本', whole_pillar: '整柱本', nayin: '納音本' },
  tongzi_sha: { off: '關閉', on: '開啟' },
  xueren_method: {
    month_branch_common: '月支通行版',
    year_branch_xingxue: '年支版（《星學大成》卷三）',
  },
  tiande_zhongyue: { swap_branch: '換支版', not_taken: '不取天德' },
  xiaoyun: { after_hour_pillar: '時柱的下一組為虛歲 1' },
  fuyin_scope: { natal_included: '含原局伏吟' },
  palace_month_change: { zhongqi: '以中氣換月' },
  tai_yuan_method: { month_pillar: '由月柱推算' },
  zodiac_year_boundary: { lichun: '立春' },
  seasonal_earth_months: { whole_month: '整月土旺' },
  month_commander_method: {
    xu_lewu_elapsed: '徐樂吾日數表、實際經過時間、滿 30 日後仍是最後一干',
  },
};

export const CALENDAR_SETTING_VALUE_LABELS: {
  readonly [K in keyof CalendarSettings]: Labels<CalendarSettings[K]>;
} = {
  year_boundary: YEAR_BOUNDARY_LABELS,
  late_zi_day: LATE_ZI_DAY_LABELS,
  late_zi_hour_stem_basis: LATE_ZI_HOUR_STEM_BASIS_LABELS,
  true_solar_time: TRUE_SOLAR_TIME_LABELS,
  lunar_table_basis: LUNAR_TABLE_BASIS_LABELS,
};

// --- 代碼列舉總表（鍵：schema 名稱或 `Schema.欄位`，與 schema.gen.ts 一一對應） -------

/** `ErrorCode` 另見 `./errors`（17 碼專屬說明，`API_*` 與未知代碼用通用說明）。 */
export const CODE_LABELS: Readonly<Record<string, Readonly<Record<string, string>>>> = {
  Occurrence: OCCURRENCE_LABELS,
  'CalendarRuleSettings.year_boundary': YEAR_BOUNDARY_LABELS,
  'CalendarRuleSettings.late_zi_day': LATE_ZI_DAY_LABELS,
  'CalendarRuleSettings.late_zi_hour_stem_basis': LATE_ZI_HOUR_STEM_BASIS_LABELS,
  'CalendarRuleSettings.true_solar_time': TRUE_SOLAR_TIME_LABELS,
  'CalendarRuleSettings.lunar_table_basis': LUNAR_TABLE_BASIS_LABELS,
  'MinuteTimeInput.precision': { minute: TIME_PRECISION_LABELS.minute },
  'ShichenTimeInput.precision': { shichen: TIME_PRECISION_LABELS.shichen },
  'UnknownTimeInput.precision': { unknown: TIME_PRECISION_LABELS.unknown },
  'NormalizedMoment.kind': MOMENT_KIND_LABELS,
  'TrueSolarTimeCorrection.not_applied_reason': TST_NOT_APPLIED_REASON_LABELS,
  SolarTermCode: SOLAR_TERM_LABELS,
  'SolarTerm.kind': SOLAR_TERM_KIND_LABELS,
  'ShichenResult.code': SHICHEN_LABELS,
  'ShichenResult.zi_part': ZI_PART_LABELS,
  'ShichenResult.judgment_basis': JUDGMENT_BASIS_LABELS,
  'LunarDate.table_basis': LUNAR_TABLE_BASIS_LABELS,
  AuxiliaryPillarRule: AUXILIARY_PILLAR_RULE_LABELS,
  'CandidateSet.condition': TRANSITION_CONDITION_LABELS,
  'BoundaryFlag.code': BOUNDARY_FLAG_LABELS,
  'Limitation.code': LIMITATION_LABELS,
  'Evidence.lunar_month_source': LUNAR_MONTH_SOURCE_LABELS,
  'CalendarResult.input_calendar': INPUT_CALENDAR_LABELS,
  'CalendarResult.data_quality_grade': DATA_QUALITY_GRADE_LABELS,
  PillarPosition: PILLAR_POSITION_LABELS,
  YinYang: YIN_YANG_LABELS,
  Gender: GENDER_LABELS,
  TenGod: TEN_GOD_LABELS,
  StemTenGod: STEM_TEN_GOD_LABELS,
  TenGodGroup: TEN_GOD_GROUP_LABELS,
  QiPosition: QI_POSITION_LABELS,
  GrowthStage: GROWTH_STAGE_LABELS,
  SeasonalState: SEASONAL_STATE_LABELS,
  NayinCode: NAYIN_LABELS,
  RelationType: RELATION_TYPE_LABELS,
  TransformationStatus: TRANSFORMATION_STATUS_LABELS,
  FuyinType: FUYIN_TYPE_LABELS,
  ShenshaCode: SHENSHA_LABELS,
  ShenshaSet: SHENSHA_SET_LABELS,
  ShenshaBasis: SHENSHA_BASIS_LABELS,
  SourceGroup: SOURCE_GROUP_LABELS,
  ShenshaMethodVersion: SHENSHA_METHOD_VERSION_LABELS,
  ShenshaNoteCode: SHENSHA_NOTE_LABELS,
  GejuName: GEJU_NAME_LABELS,
  GejuCategory: GEJU_CATEGORY_LABELS,
  GejuExceptionCode: GEJU_EXCEPTION_LABELS,
  CongType: CONG_TYPE_LABELS,
  CongLabel: CONG_LABEL_LABELS,
  HuaqiLabel: HUAQI_LABEL_LABELS,
  GateState: GATE_STATE_LABELS,
  MainStatus: MAIN_STATUS_LABELS,
  YinbiCondition: YINBI_CONDITION_LABELS,
  PairingGrade: PAIRING_GRADE_LABELS,
  ConditionSource: CONDITION_SOURCE_LABELS,
  YinbiRootSource: YINBI_ROOT_SOURCE_LABELS,
  StrongRootKind: STRONG_ROOT_KIND_LABELS,
  RootStrength: ROOT_STRENGTH_LABELS,
  DayunDirection: DAYUN_DIRECTION_LABELS,
  QiyunConversion: QIYUN_CONVERSION_LABELS,
  AttributionKind: ATTRIBUTION_KIND_LABELS,
  SegmentStatus: SEGMENT_STATUS_LABELS,
  SegmentCondition: SEGMENT_CONDITION_LABELS,
  BoundaryKind: BOUNDARY_KIND_LABELS,
  EventType: EVENT_TYPE_LABELS,
  EventTargetKind: EVENT_TARGET_KIND_LABELS,
  UndeterminedReason: UNDETERMINED_REASON_LABELS,
  PartialBasis: PARTIAL_BASIS_LABELS,
  NoticeCode: NOTICE_LABELS,
  LabelCode: LABEL_CODE_LABELS,
  AgeNoteCode: AGE_NOTE_LABELS,
  ChildhoodGanzhiCode: CHILDHOOD_GANZHI_LABELS,
  Confidence: CONFIDENCE_LABELS,
  ResultKind: RESULT_KIND_LABELS,
  ...Object.fromEntries(
    Object.entries(BAZI_SETTING_VALUE_LABELS).map(([key, table]) => [
      `BaziRuleSettings.${key}`,
      table,
    ]),
  ),
  'UndeterminedField.upstream_code': LIMITATION_LABELS,
  'BoundaryFlagExtension.code': BOUNDARY_FLAG_LABELS,
  'Member.kind': MEMBER_KIND_LABELS,
  'MonthOrderBasis.lu_ren_jie_position': LU_REN_JIE_LABELS,
  'MonthOrderGeju.kind': MONTH_ORDER_KIND_LABELS,
  'ZaqiGround.kind': ZAQI_GROUND_KIND_LABELS,
  'ZaqiGround.meeting_type': JU_TYPE_LABELS,
  'YinbiRoot.ten_god_group': YINBI_GROUP_LABELS,
  'FormedJu.type': JU_TYPE_LABELS,
  'ChartEvent.upgrade_to': { BRANCH_THREE_HARMONY: RELATION_TYPE_LABELS.BRANCH_THREE_HARMONY },
  'BaziChart.data_quality_grade': DATA_QUALITY_GRADE_LABELS,
  'ChartCandidate.condition': TRANSITION_CONDITION_LABELS,
};

// --- 邊界旗標受影響欄位（data-model §2.26.2：46 項封閉詞彙與固定次序） ---------------

export const AFFECTED_FIELD_POINTERS = [
  '/pillars/year',
  '/pillars/year/stem_ten_god',
  '/pillars/year/hidden_stems',
  '/pillars/year/growth_stage',
  '/pillars/year/growth_stage_evidence',
  '/pillars/year/in_void/day_xun',
  '/pillars/month',
  '/pillars/month/stem_ten_god',
  '/pillars/month/hidden_stems',
  '/pillars/month/growth_stage',
  '/pillars/month/growth_stage_evidence',
  '/pillars/month/in_void/day_xun',
  '/pillars/month/in_void/year_xun',
  '/pillars/day',
  '/pillars/day/in_void/year_xun',
  '/pillars/hour',
  '/pillars/hour/stem_ten_god',
  '/pillars/hour/hidden_stems',
  '/pillars/hour/growth_stage',
  '/pillars/hour/growth_stage_evidence',
  '/pillars/hour/in_void/day_xun',
  '/pillars/hour/in_void/year_xun',
  '/day_master',
  '/day_master_roots',
  '/ten_god_counts',
  '/five_element_distribution',
  '/void',
  '/relations',
  '/fuyin_marks',
  '/shensha',
  '/geju',
  '/dayun/direction',
  '/dayun/direction_basis',
  '/dayun/qiyun',
  '/dayun/childhood',
  '/dayun/steps',
  '/dayun/end_boundary',
  '/liunian',
  '/auxiliary_pillars/tai_yuan',
  '/auxiliary_pillars/tai_xi',
  '/auxiliary_pillars/palaces',
  '/zodiac_branch',
  '/sun_signs',
  '/seasonal_states',
  '/month_commander',
  '/xiaoyun',
] as const;

export type AffectedFieldPointer = (typeof AFFECTED_FIELD_POINTERS)[number];

/**
 * 柱 pointer 表示整柱；子欄位 pointer 只指該欄位（例如時干十神），不表示整柱干支改變。
 * 陣列級 `/dayun/steps`、`/liunian` 只表示清單中部分項目可能受影響（§2.26.2）。
 */
export const AFFECTED_FIELD_LABELS: Labels<AffectedFieldPointer> = {
  '/pillars/year': '年柱（整柱）',
  '/pillars/year/stem_ten_god': '年干的十神',
  '/pillars/year/hidden_stems': '年支藏干及其十神',
  '/pillars/year/growth_stage': '年柱的長生',
  '/pillars/year/growth_stage_evidence': '年柱長生的依據',
  '/pillars/year/in_void/day_xun': '年柱是否落空亡（日旬）',
  '/pillars/month': '月柱（整柱）',
  '/pillars/month/stem_ten_god': '月干的十神',
  '/pillars/month/hidden_stems': '月支藏干及其十神',
  '/pillars/month/growth_stage': '月柱的長生',
  '/pillars/month/growth_stage_evidence': '月柱長生的依據',
  '/pillars/month/in_void/day_xun': '月柱是否落空亡（日旬）',
  '/pillars/month/in_void/year_xun': '月柱是否落空亡（年旬）',
  '/pillars/day': '日柱（整柱）',
  '/pillars/day/in_void/year_xun': '日柱是否落空亡（年旬）',
  '/pillars/hour': '時柱（整柱）',
  '/pillars/hour/stem_ten_god': '時干的十神',
  '/pillars/hour/hidden_stems': '時支藏干及其十神',
  '/pillars/hour/growth_stage': '時柱的長生',
  '/pillars/hour/growth_stage_evidence': '時柱長生的依據',
  '/pillars/hour/in_void/day_xun': '時柱是否落空亡（日旬）',
  '/pillars/hour/in_void/year_xun': '時柱是否落空亡（年旬）',
  '/day_master': '日主',
  '/day_master_roots': '日主通根',
  '/ten_god_counts': '十神計數',
  '/five_element_distribution': '五行分佈',
  '/void': '空亡',
  '/relations': '干支關係',
  '/fuyin_marks': '原局伏吟',
  '/shensha': '神煞',
  '/geju': '格局名稱與候選',
  '/dayun/direction': '大運方向',
  '/dayun/direction_basis': '大運方向的依據',
  '/dayun/qiyun': '起運',
  '/dayun/childhood': '童限',
  '/dayun/steps': '大運各步（部分項目可能受影響）',
  '/dayun/end_boundary': '大運結束界限',
  '/liunian': '流年（部分項目可能受影響）',
  '/auxiliary_pillars/tai_yuan': '胎元',
  '/auxiliary_pillars/tai_xi': '胎息',
  '/auxiliary_pillars/palaces': '命宮與身宮',
  '/zodiac_branch': '生肖',
  '/sun_signs': '星座',
  '/seasonal_states': '五行在出生月份的狀態',
  '/month_commander': '司令',
  '/xiaoyun': '小運',
};

/** 詞彙外的 pointer（不應出現）只顯示通用標籤，不回顯原字串。 */
export const OTHER_AFFECTED_FIELD_LABEL = '其他命盤欄位';
