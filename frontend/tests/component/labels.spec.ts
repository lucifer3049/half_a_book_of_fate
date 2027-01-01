/**
 * T111：代碼對照（FR-066；SC-015；US4 #7；R-16）。
 *
 * - `src/api/schema.gen.ts` 的每個代碼列舉（具名 schema 與物件內的字串列舉，
 *   `@constant` 除外），在 `src/labels/` 都有繁體中文名稱：型別上以
 *   `Record<代碼型別, string>` 檢查，執行期另以 TypeScript 解析產生檔逐一比對。
 * - 17 個錯誤碼（002 端點 16 碼＋`CAL_RATE_LIMITED`）各有說明、修正方式與對應欄位；
 *   `API_*` 與未知代碼顯示通用說明。
 * - `bazi_affected_fields` 的 46 項 pointer（data-model §2.26.2）各有繁中標籤。
 *
 * 預期值來源：spec FR-050、FR-058、FR-064～FR-066、US4 #7、#11；data-model §1.1、
 * §1.3、§1.4、§1.6、§1.8、§1.9、§1.17、§2.26.2。字面量抄自上述文件，不由被測程式推算。
 *
 * T323（FR-090；SC-032；US4 #13）：天干、地支的五行與陰陽，供當步大運與流年對照。字面量是
 * 固定的對照（甲為陽木、巳為陰火），另與全部頁面 fixture 中後端給四柱的值核對。
 *
 * T369（FR-065、FR-087、FR-093；SC-021）：災煞的名稱與天官貴人的兩則口徑註記，文字抄自 ui-content §8。
 * 恐慌用語改用共用的比對，只有神煞的名稱算名稱節點。
 */
import ts from 'typescript';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import schemaSource from '../../src/api/schema.gen.ts?raw';
import {
  AFFECTED_FIELD_LABELS,
  AFFECTED_FIELD_POINTERS,
  BAZI_SETTING_NAMES,
  BAZI_SETTING_VALUE_LABELS,
  BRANCH_ELEMENTS,
  BRANCH_NAMES,
  BRANCH_YIN_YANG,
  CODE_LABELS,
  ELEMENT_NAMES,
  ERROR_LABELS,
  GENERIC_ERROR_LABEL,
  type ErrorLabel,
  LABEL_CODE_LABELS,
  NOTICE_LABELS,
  SHENSHA_NEUTRAL_NOTE,
  SHENSHA_NOTE_LABELS,
  STEM_ELEMENTS,
  STEM_NAMES,
  STEM_YIN_YANG,
  YIN_YANG_LABELS,
  branchName,
  commanderName,
  elementName,
  errorLabel,
  ganzhiName,
  pointerLabel,
  stemName,
  sunSignName,
  zodiacName,
} from '../../src/labels';
import { panicWordsIn, type PlacedText } from '../panicWords';
import { PANIC_WORDS } from './panic-words-support';

it('FR-094：五種月份關係與十神分組（ui-content §13）', async () => {
  const labels = await import('../../src/labels');
  expect(labels.SUPPORT_MONTH).toEqual({
    wang: '幫',
    xiang: '幫',
    xiu: '不幫',
    qiu: '不幫',
    si: '不幫',
  });
  expect(labels.SUPPORT_GROUP).toEqual({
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
  });
});

/** 解析 schema.gen.ts，收集每個字串列舉：鍵為 schema 名稱或 `Schema.欄位`。 */
function collectEnums(source: string): Map<string, string[]> {
  const file = ts.createSourceFile('schema.gen.ts', source, ts.ScriptTarget.Latest, true);
  const found = new Map<string, string[]>();
  const isConstant = (node: ts.Node): boolean =>
    ts.getJSDocTags(node).some((tag) => tag.tagName.text === 'constant');
  const nameOf = (name: ts.PropertyName): string => name.getText(file).replace(/^"|"$/g, '');

  const visit = (type: ts.TypeNode, key: string): void => {
    if (ts.isParenthesizedTypeNode(type)) return visit(type.type, key);
    if (ts.isArrayTypeNode(type)) return visit(type.elementType, key);
    if (ts.isIntersectionTypeNode(type)) {
      type.types.forEach((part) => visit(part, key));
      return;
    }
    if (ts.isTypeLiteralNode(type)) {
      for (const member of type.members) {
        if (ts.isPropertySignature(member) && member.type && !isConstant(member)) {
          visit(member.type, `${key}.${nameOf(member.name)}`);
        }
      }
      return;
    }
    const values: string[] = [];
    let onlyStrings = true;
    const collect = (node: ts.TypeNode): void => {
      if (ts.isParenthesizedTypeNode(node)) return collect(node.type);
      if (ts.isUnionTypeNode(node)) {
        node.types.forEach(collect);
        return;
      }
      if (ts.isLiteralTypeNode(node)) {
        if (node.literal.kind === ts.SyntaxKind.NullKeyword) return;
        if (ts.isStringLiteral(node.literal)) {
          values.push(node.literal.text);
          return;
        }
      }
      onlyStrings = false;
    };
    collect(type);
    if (onlyStrings && values.length > 0) found.set(key, values);
  };

  file.forEachChild((node) => {
    if (!ts.isInterfaceDeclaration(node) || node.name.text !== 'components') return;
    for (const member of node.members) {
      if (!ts.isPropertySignature(member) || nameOf(member.name!) !== 'schemas') continue;
      const schemas = member.type;
      if (!schemas || !ts.isTypeLiteralNode(schemas)) continue;
      for (const schema of schemas.members) {
        if (ts.isPropertySignature(schema) && schema.type && !isConstant(schema)) {
          visit(schema.type, nameOf(schema.name));
        }
      }
    }
  });
  return found;
}

const ENUMS = collectEnums(schemaSource);
const CJK = /[㐀-鿿]/;

// spec FR-059、SC-020：畫面上不得出現的判斷層用語；恐慌用語（SC-021）另用 `panicWordsIn` 檢查。
const FORBIDDEN_TERMS = [
  '日主強弱',
  '用神',
  '喜神',
  '忌神',
  '喜忌',
  '吉凶',
  '成敗',
  '清濁',
] as const;

// spec FR-050、FR-066、US4 #7：002 端點 16 碼＋001 專屬 CAL_RATE_LIMITED。
const UI_ERROR_CODES = [
  'CAL_TIMEZONE_MISSING',
  'CAL_TIMEZONE_INVALID',
  'CAL_INVALID_DATETIME',
  'CAL_YEAR_OUT_OF_RANGE',
  'CAL_NONEXISTENT_LOCAL_TIME',
  'CAL_AMBIGUOUS_LOCAL_TIME',
  'CAL_INVALID_LUNAR_DATE',
  'CAL_UNKNOWN_RULE_SETTING',
  'CAL_LONGITUDE_REQUIRED',
  'CAL_LONGITUDE_INVALID',
  'CAL_ZI_HOUR_UNSPECIFIED',
  'CAL_INSUFFICIENT_INPUT',
  'CAL_RATE_LIMITED',
  'BAZI_GENDER_REQUIRED',
  'BAZI_GENDER_INVALID',
  'BAZI_UNKNOWN_RULE_SETTING',
  'BAZI_RATE_LIMITED',
] as const;

// data-model §2.26.2，依編號 1～46。
const POINTERS_2_26_2 = [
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

/** 先斷言存在再取用，未實作時以斷言失敗呈現。 */
function errorOf(code: (typeof UI_ERROR_CODES)[number]): ErrorLabel {
  const label: ErrorLabel | undefined = ERROR_LABELS[code];
  expect(label, code).toBeDefined();
  return label ?? GENERIC_ERROR_LABEL;
}

const ERROR_FIXTURES = import.meta.glob<{ error: { code: string } }>('../fixtures/errors/*.json', {
  eager: true,
  import: 'default',
});
const CHART_FIXTURES = import.meta.glob<components['schemas']['BaziChartResponse']>(
  '../fixtures/bazi-*.json',
  { eager: true, import: 'default' },
);

describe('schema.gen.ts 的代碼列舉都有繁中名稱', () => {
  it('解析出代碼列舉（自檢）', () => {
    expect(ENUMS.get('TenGod')).toHaveLength(10);
    expect(ENUMS.get('ShenshaCode')).toHaveLength(41);
    expect(ENUMS.get('ShichenResult.zi_part')).toEqual(['early', 'late']);
    expect(ENUMS.has('DayPillarAnchor.date')).toBe(false); // @constant
    expect(ENUMS.size).toBeGreaterThan(80);
  });

  const enumKeys = [...ENUMS.keys()].filter((key) => key !== 'ErrorCode');
  it.each(enumKeys)('%s 每個代碼都有名稱', (key) => {
    const table = CODE_LABELS[key];
    expect(table, key).toBeDefined();
    expect(Object.keys(table ?? {}).sort()).toEqual([...(ENUMS.get(key) ?? [])].sort());
    for (const label of Object.values(table ?? {})) {
      expect(label).toMatch(CJK);
    }
  });

  it('對照表沒有 schema.gen.ts 以外的列舉', () => {
    expect(Object.keys(CODE_LABELS).sort()).toEqual(enumKeys.sort());
  });

  it('所有名稱與說明都不含判斷層或恐慌用語', () => {
    const { ShenshaCode: shenshaNames, ...otherTables } = CODE_LABELS;
    const others = [
      ...Object.values(otherTables).flatMap((table) => Object.values(table)),
      ...Object.values(AFFECTED_FIELD_LABELS),
      ...Object.values(ERROR_LABELS).flatMap((e) => [e.title, e.description, e.remedy]),
      GENERIC_ERROR_LABEL.title,
      GENERIC_ERROR_LABEL.description,
      GENERIC_ERROR_LABEL.remedy,
    ];
    const texts: PlacedText[] = [
      ...Object.values(shenshaNames ?? {}).map((text) => ({ place: 'name' as const, text })),
      ...others.map((text) => ({ place: 'other' as const, text })),
    ];
    for (const placed of texts) {
      for (const term of FORBIDDEN_TERMS) {
        expect(placed.text, placed.text).not.toContain(term);
      }
      expect(panicWordsIn([placed], PANIC_WORDS), placed.text).toEqual([]);
    }
  });
});

describe('素材代碼表（data-model §1）', () => {
  it('天干、地支、五行依契約編號（甲=0、子=0、木=0）', () => {
    expect(STEM_NAMES).toEqual(['甲', '乙', '丙', '丁', '戊', '己', '庚', '辛', '壬', '癸']);
    expect(BRANCH_NAMES).toEqual([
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
    ]);
    expect(ELEMENT_NAMES).toEqual(['木', '火', '土', '金', '水']);
    expect(stemName(6)).toBe('庚');
    expect(branchName(5)).toBe('巳');
    expect(elementName(3)).toBe('金');
    expect(ganzhiName({ stem: 6, branch: 6 })).toBe('庚午');
  });

  it('每個天干、地支的陰陽與五行（T323；FR-090）', () => {
    expect(STEM_YIN_YANG).toHaveLength(10);
    expect(BRANCH_YIN_YANG).toHaveLength(12);
    expect(BRANCH_ELEMENTS).toHaveLength(12);
    const stems = STEM_NAMES.map(
      (name, i) => name + YIN_YANG_LABELS[STEM_YIN_YANG[i]!] + elementName(STEM_ELEMENTS[i]!),
    );
    const branches = BRANCH_NAMES.map(
      (name, i) => name + YIN_YANG_LABELS[BRANCH_YIN_YANG[i]!] + elementName(BRANCH_ELEMENTS[i]!),
    );
    expect(stems).toEqual(
      '甲陽木 乙陰木 丙陽火 丁陰火 戊陽土 己陰土 庚陽金 辛陰金 壬陽水 癸陰水'.split(' '),
    );
    expect(branches).toEqual(
      '子陽水 丑陰土 寅陽木 卯陰木 辰陽土 巳陰火 午陽火 未陰土 申陽金 酉陰金 戌陽土 亥陰水'.split(
        ' ',
      ),
    );
  });

  it('陰陽與五行的對照和後端給四柱的值一致，每個天干、地支都有核對到（T323；SC-032）', () => {
    const charts = Object.values(CHART_FIXTURES).flatMap(({ chart, candidates }) =>
      chart ? [chart] : (candidates ?? []).map((candidate) => candidate.chart),
    );
    const pillars = charts.flatMap((chart) =>
      Object.values(chart.pillars).filter((pillar) => pillar !== null),
    );
    expect(new Set(pillars.map(({ ganzhi }) => ganzhi.stem)).size).toBe(10);
    expect(new Set(pillars.map(({ ganzhi }) => ganzhi.branch)).size).toBe(12);
    for (const pillar of pillars) {
      const { stem, branch } = pillar.ganzhi;
      expect([STEM_YIN_YANG[stem], STEM_ELEMENTS[stem]], stemName(stem)).toEqual([
        pillar.stem_yin_yang,
        pillar.stem_element,
      ]);
      expect([BRANCH_YIN_YANG[branch], BRANCH_ELEMENTS[branch]], branchName(branch)).toEqual([
        pillar.branch_yin_yang,
        pillar.branch_element,
      ]);
    }
  });

  it('十神（§1.1）', () => {
    expect(CODE_LABELS.TenGod).toEqual({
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
    });
  });

  it('十二長生（§1.3）', () => {
    expect(CODE_LABELS.GrowthStage).toEqual({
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
    });
  });

  it('生肖依地支、星座依牡羊起的編號（data-model §2.33；T272）', () => {
    expect(Array.from({ length: 12 }, (_, branch) => zodiacName(branch)).join('')).toBe(
      '鼠牛虎兔龍蛇馬羊猴雞狗豬',
    );
    expect(Array.from({ length: 12 }, (_, sign) => sunSignName(sign))).toEqual([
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
    ]);
    expect([zodiacName(12), sunSignName(12)]).toEqual(['？', '？']);
  });

  it('旺相休囚死與司令天干的五行（data-model §2.34；T272）', () => {
    expect(CODE_LABELS.SeasonalState).toEqual({
      wang: '旺',
      xiang: '相',
      xiu: '休',
      qiu: '囚',
      si: '死',
    });
    const names = Array.from({ length: 10 }, (_, stem) => commanderName([stem]));
    expect(names).toEqual('甲木 乙木 丙火 丁火 戊土 己土 庚金 辛金 壬水 癸水'.split(' '));
    expect(commanderName([4, 5])).toBe('戊己土');
  });

  it('換司令的原因與第十八輪的固定設定（ui-content §7；T272）', () => {
    expect(CODE_LABELS.UndeterminedReason?.COMMANDER_BOUNDARY_WITHIN_WINDOW).toBe(
      '可能時段內換了司令',
    );
    expect(CODE_LABELS['BaziRuleSettings.xiaoyun']).toEqual({
      after_hour_pillar: '時柱的下一組為虛歲 1',
    });
    expect(CODE_LABELS['BaziRuleSettings.zodiac_year_boundary']).toEqual({ lichun: '立春' });
    expect(CODE_LABELS['BaziRuleSettings.seasonal_earth_months']).toEqual({
      whole_month: '整月土旺',
    });
    expect(CODE_LABELS['BaziRuleSettings.month_commander_method']).toEqual({
      xu_lewu_elapsed: '徐樂吾日數表、實際經過時間、滿 30 日後仍是最後一干',
    });
  });

  it('納音（§1.4）', () => {
    expect(CODE_LABELS.NayinCode).toEqual({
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
    });
  });

  it('干支關係（§1.6）', () => {
    expect(CODE_LABELS.RelationType).toEqual({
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
    });
  });

  it('神煞（§1.8）', () => {
    expect(CODE_LABELS.ShenshaCode).toEqual({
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
    });
  });

  it('年干、日干的來源與第十九輪的口徑註記（T298；ui-content §8）', () => {
    expect(CODE_LABELS.ShenshaBasis?.year_stem).toBe('以年干查');
    expect(CODE_LABELS.SourceGroup).toMatchObject({
      year_stem_group: '年干組',
      day_stem_group: '日干組',
    });
    expect(CODE_LABELS.ShenshaNoteCode).toMatchObject({
      FUXING_MAO_COMMON_TABLE: '歌訣只有丑，卯是通行表加上的。',
      HONGYAN_YI_ALT_SHEN: '乙日另有一說是申。',
    });
  });

  it('天官貴人的口徑註記：丁、己、壬一則，戊一則（T369；FR-087；ui-content §8）', () => {
    expect(CODE_LABELS.ShenshaNoteCode).toMatchObject({
      TIANGUAN_CLASSICAL_TABLE: '依《五行精紀》的歌訣；部分網站用的是另一個地支。',
      TIANGUAN_WU_ALT_CHOU: '戊取卯；《五行精紀》的歌訣寫丑，部分網站寫戌。',
    });
  });

  it('通行表的舊註記已移除（T369）', () => {
    expect(CODE_LABELS.ShenshaNoteCode).not.toHaveProperty('TIANGUAN_COMMON_TABLE');
  });

  it('設定名稱與值不以「自坐」稱呼神煞（T298；FR-086；ui-content §8 改字一覽）', () => {
    expect(BAZI_SETTING_NAMES.shensha_self_seat).toBe('神煞落在本柱');
    expect(BAZI_SETTING_VALUE_LABELS.shensha_self_seat).toEqual({
      exclude_with_flag: '排除基準柱，另外標示',
      include: '計入命中',
    });
    const texts = [
      ...Object.values(BAZI_SETTING_NAMES),
      ...Object.values(CODE_LABELS).flatMap((table) => Object.values(table)),
    ];
    expect(texts.filter((text) => text.includes('自坐'))).toEqual([]);
  });

  it('格局名稱（§1.9）', () => {
    expect(CODE_LABELS.GejuName).toMatchObject({
      jianlu_ge: '建祿格',
      yuejie_ge: '月劫格',
      zaqi_ge: '雜氣格',
      qisha_ge: '七殺格',
    });
  });

  it('天剋地沖分兩向（§1.13、US4 #3）', () => {
    expect(CODE_LABELS.EventType?.SUI_KE_RI).toContain('歲剋日');
    expect(CODE_LABELS.EventType?.RI_KE_SUI).toContain('日剋歲');
  });

  it('提示、標示與中性說明（FR-064、FR-065、US4 #11、§1.17）', () => {
    expect(NOTICE_LABELS.TRADITIONAL_CULTURE_REFERENCE).toBe(
      '傳統命理僅供文化參考與自我探索，結果為傾向而非斷言',
    );
    expect(LABEL_CODE_LABELS.QUANTITATIVE_AID).toBe('量化輔助');
    expect(LABEL_CODE_LABELS.GATE_EVIDENCE).toBe('閘門證據值');
    expect(LABEL_CODE_LABELS.CANDIDATE_NOT_CONCLUSION).toBe('候選、非定論');
    expect(LABEL_CODE_LABELS.TRADITIONAL_TERM).toBe('傳統說法');
    expect(SHENSHA_NEUTRAL_NOTE).toBe('傳統象徵說法，僅供文化參考');
    expect(SHENSHA_NOTE_LABELS.TONGZI_FOLK_NO_CLASSICAL_SOURCE).toContain('民間說法');
    expect(SHENSHA_NOTE_LABELS.PIMA_NO_CLASSICAL_SOURCE).toContain('未見古籍出處');
  });
});

describe('錯誤碼（FR-066、US4 #7）', () => {
  it('恰為 17 個錯誤碼各有說明、修正方式與對應欄位', () => {
    expect(Object.keys(ERROR_LABELS).sort()).toEqual([...UI_ERROR_CODES].sort());
    for (const code of UI_ERROR_CODES) {
      const label = errorOf(code);
      expect(label.title, code).toMatch(CJK);
      expect(label.description, code).toMatch(CJK);
      expect(label.remedy, code).toMatch(CJK);
      expect(label, code).toHaveProperty('field');
    }
  });

  it('17 碼加上 API_* 正好是 schema.gen.ts 的 ErrorCode', () => {
    const all = ENUMS.get('ErrorCode') ?? [];
    expect(all).toHaveLength(25);
    expect(all.filter((code) => !code.startsWith('API_')).sort()).toEqual(
      [...UI_ERROR_CODES].sort(),
    );
  });

  it('CAL_AMBIGUOUS_LOCAL_TIME 讓使用者選較早或較晚的一次', () => {
    const label = errorOf('CAL_AMBIGUOUS_LOCAL_TIME');
    expect(label.remedy).toContain('較早');
    expect(label.remedy).toContain('較晚');
    expect(label.field).toBe('occurrence');
  });

  it('CAL_ZI_HOUR_UNSPECIFIED 要求選擇午夜前後', () => {
    const label = errorOf('CAL_ZI_HOUR_UNSPECIFIED');
    expect(label.remedy).toContain('午夜前');
    expect(label.remedy).toContain('午夜後');
    expect(label.field).toBe('zi_part');
  });

  it('速率限制提示稍後再試，不對應欄位', () => {
    expect(errorOf('BAZI_RATE_LIMITED').remedy).toContain('稍後再試');
    expect(errorOf('BAZI_RATE_LIMITED').field).toBeNull();
    expect(errorOf('CAL_RATE_LIMITED').remedy).toContain('稍後再試');
    expect(errorOf('CAL_RATE_LIMITED').field).toBeNull();
  });

  it('性別錯誤標示性別欄並說明用途（US4 #6）', () => {
    expect(errorOf('BAZI_GENDER_REQUIRED').field).toBe('gender');
    expect(errorOf('BAZI_GENDER_INVALID').field).toBe('gender');
    expect(errorOf('BAZI_GENDER_REQUIRED').description).toContain('只用來決定大運順逆');
  });

  it('其他可對應欄位的錯誤標示該欄位', () => {
    expect(errorOf('CAL_TIMEZONE_MISSING').field).toBe('place');
    expect(errorOf('CAL_TIMEZONE_INVALID').field).toBe('place');
    expect(errorOf('CAL_LONGITUDE_REQUIRED').field).toBe('longitude');
    expect(errorOf('CAL_LONGITUDE_INVALID').field).toBe('longitude');
    expect(errorOf('CAL_NONEXISTENT_LOCAL_TIME').field).toBe('time');
    expect(errorOf('CAL_INVALID_LUNAR_DATE').field).toBe('date');
  });

  it.each(['API_INTERNAL_ERROR', 'API_REQUEST_MALFORMED', 'API_SERVICE_UNAVAILABLE'])(
    '%s 顯示通用說明',
    (code) => {
      expect(errorLabel(code)).toBe(GENERIC_ERROR_LABEL);
    },
  );

  it('所有 API_* 與未知代碼都顯示通用說明', () => {
    for (const code of (ENUMS.get('ErrorCode') ?? []).filter((c) => c.startsWith('API_'))) {
      expect(errorLabel(code), code).toBe(GENERIC_ERROR_LABEL);
    }
    expect(errorLabel('BAZI_SOMETHING_NEW')).toBe(GENERIC_ERROR_LABEL);
    expect(errorLabel('')).toBe(GENERIC_ERROR_LABEL);
    expect(errorLabel(null)).toBe(GENERIC_ERROR_LABEL);
    expect(errorLabel('__proto__')).toBe(GENERIC_ERROR_LABEL);
    expect(errorLabel('toString')).toBe(GENERIC_ERROR_LABEL);
    expect(GENERIC_ERROR_LABEL.field).toBeNull();
    expect(GENERIC_ERROR_LABEL.remedy).toMatch(CJK);
  });

  it('17 個錯誤 fixture 都對應到專屬說明', () => {
    const codes = Object.values(ERROR_FIXTURES).map((body) => body.error.code);
    expect(codes.sort()).toEqual([...UI_ERROR_CODES].sort());
    for (const code of codes) {
      expect(errorLabel(code), code).not.toBe(GENERIC_ERROR_LABEL);
      expect(errorLabel(code)).toBe(ERROR_LABELS[code as (typeof UI_ERROR_CODES)[number]]);
    }
  });
});

describe('受影響欄位 pointer（data-model §2.26.2）', () => {
  it('46 項 pointer 依固定次序', () => {
    expect(AFFECTED_FIELD_POINTERS).toEqual(POINTERS_2_26_2);
  });

  it.each(POINTERS_2_26_2)('%s 有繁中標籤', (pointer) => {
    expect(AFFECTED_FIELD_LABELS[pointer] ?? '').toMatch(CJK);
    expect(pointerLabel(pointer)).toBe(AFFECTED_FIELD_LABELS[pointer]);
  });

  it('輔助干支的 pointer 寫出項目名稱（FR-005、FR-073）', () => {
    expect(pointerLabel('/auxiliary_pillars/tai_yuan')).toBe('胎元');
    expect(pointerLabel('/auxiliary_pillars/tai_xi')).toBe('胎息');
    expect(pointerLabel('/auxiliary_pillars/palaces')).toBe('命宮與身宮');
  });

  it('第十八輪的五項寫出項目名稱（FR-005；T272）', () => {
    expect(
      ['/zodiac_branch', '/sun_signs', '/seasonal_states', '/month_commander', '/xiaoyun'].map(
        pointerLabel,
      ),
    ).toEqual(['生肖', '星座', '五行在出生月份的狀態', '司令', '小運']);
  });

  it('子欄位 pointer 的標籤不寫成整柱干支改變', () => {
    const subfields = POINTERS_2_26_2.filter((p) => /^\/pillars\/[a-z]+\/.+/.test(p));
    expect(subfields).toHaveLength(18); // §2.26.2 第 1～22 項扣除 4 個整柱 pointer
    const pillarLabels = new Set(
      ['/pillars/year', '/pillars/month', '/pillars/day', '/pillars/hour'].map((p) =>
        pointerLabel(p),
      ),
    );
    for (const pointer of subfields) {
      const label = pointerLabel(pointer);
      expect(label, pointer).not.toContain('干支');
      expect(label, pointer).not.toContain('整柱');
      expect(pillarLabels.has(label), pointer).toBe(false);
    }
    expect(pointerLabel('/pillars/hour/stem_ten_god')).toContain('十神');
    expect(pointerLabel('/pillars/month/hidden_stems')).toContain('藏干');
    expect(pointerLabel('/pillars/year/growth_stage')).toContain('長生');
    expect(pointerLabel('/pillars/day/in_void/year_xun')).toContain('空亡');
  });

  it('陣列級 /dayun/steps、/liunian 表示部分項目可能受影響', () => {
    expect(pointerLabel('/dayun/steps')).toContain('部分項目可能受影響');
    expect(pointerLabel('/liunian')).toContain('部分項目可能受影響');
  });

  it('詞彙外的 pointer 顯示通用標籤，不回顯原字串', () => {
    const label = pointerLabel('/pillars/hour/ganzhi');
    expect(label).toMatch(CJK);
    expect(label).not.toContain('/pillars');
  });
});
