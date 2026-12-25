/**
 * T118（ErrorPanel）：US4 #7 逐一以 17 個錯誤 fixture 驗證顯示（FR-066、FR-067；SC-015）。
 *
 * - 每個錯誤碼顯示繁體中文說明與修正方式；錯誤以 `role="alert"`（aria-live）宣告。
 * - 不回顯使用者輸入，也不顯示後端的英文 message、request_id 或 details 原值。
 * - `API_*`、未知代碼與無法解析的回應（code 為 null）顯示通用說明。
 *
 * 資料來源：`tests/fixtures/errors/*.json`（T110 手寫的 17 個錯誤回應：002 端點 16 碼＋
 * `CAL_RATE_LIMITED`）。預期文案抄自已審查的 `src/labels/errors.ts` 字面值；spec FR-066 指定
 * 的三項語意（重複時刻選較早或較晚、子時選午夜前後、速率限制稍後再試）另行斷言。
 * 金絲雀出生資料為可辨識的合成資料（FR-052）。
 */
import { mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import ErrorPanel from '../../src/components/bazi/ErrorPanel.vue';
import { ERROR_LABELS } from '../../src/labels';
import { useChartStore } from '../../src/stores/chart';

type ErrorResponse = components['schemas']['ErrorResponse'];
type BaziChartRequest = components['schemas']['BaziChartRequest'];

const ERRORS = import.meta.glob<ErrorResponse>('../fixtures/errors/*.json', {
  eager: true,
  import: 'default',
});

const EXPECTED: Record<string, { title: string; remedy: string }> = {
  CAL_TIMEZONE_MISSING: {
    title: '請選擇出生地時區',
    remedy: '請選擇出生地。',
  },
  CAL_TIMEZONE_INVALID: { title: '無法辨識這個時區', remedy: '請重新選擇出生地。' },
  CAL_INVALID_DATETIME: { title: '日期或時間不正確', remedy: '請檢查出生年、月、日與時間。' },
  CAL_YEAR_OUT_OF_RANGE: { title: '年份超出支援範圍', remedy: '請確認出生年份。' },
  CAL_NONEXISTENT_LOCAL_TIME: {
    title: '出生地沒有這個時刻',
    remedy: '請確認出生時間，改填當時鐘錶上實際的時間。',
  },
  CAL_AMBIGUOUS_LOCAL_TIME: {
    title: '這個時刻在出生地出現兩次',
    remedy: '請選擇出生在較早的一次，還是較晚的一次。',
  },
  CAL_INVALID_LUNAR_DATE: {
    title: '農曆日期不存在',
    remedy: '請確認農曆月、日，以及是否為閏月。',
  },
  CAL_UNKNOWN_RULE_SETTING: {
    title: '無法辨識曆法設定',
    remedy: '請在對照選項重新選擇曆法設定。',
  },
  CAL_LONGITUDE_REQUIRED: {
    title: '採用真太陽時需要經度',
    remedy: '請填寫出生地經度，或關閉真太陽時。',
  },
  CAL_LONGITUDE_INVALID: { title: '經度不正確', remedy: '請重新填寫出生地經度。' },
  CAL_ZI_HOUR_UNSPECIFIED: {
    title: '子時需要指明午夜前後',
    remedy: '請選擇出生在午夜前，還是午夜後。',
  },
  CAL_INSUFFICIENT_INPUT: { title: '出生資料不足', remedy: '請補齊出生年、月、日。' },
  CAL_RATE_LIMITED: { title: '請求太頻繁', remedy: '請稍後再試。' },
  BAZI_GENDER_REQUIRED: { title: '請選擇性別', remedy: '請在「性別」選擇男或女。' },
  BAZI_GENDER_INVALID: { title: '性別不正確', remedy: '請重新選擇性別。' },
  BAZI_UNKNOWN_RULE_SETTING: {
    title: '無法辨識流派設定',
    remedy: '請在對照選項重新選擇流派設定。',
  },
  BAZI_RATE_LIMITED: { title: '排盤請求太頻繁', remedy: '請稍後再試。' },
};

const GENERIC_TITLE = '暫時無法完成排盤';

const CANARY_REQUEST: BaziChartRequest = {
  calendar: 'gregorian',
  gregorian_date: { year: 1977, month: 7, day: 17 },
  lunar_date: null,
  time: { precision: 'minute', hour: 7, minute: 17 },
  timezone: 'Pacific/Chatham',
  occurrence: null,
  longitude: 176.4321,
  date_uncertain: false,
  gender: 'female',
  calendar_settings: null,
  bazi_settings: null,
};
const CANARY_STRINGS = ['1977', '07:17', '7:17', '176.4321', 'Pacific/Chatham', 'female'];

function collectStrings(value: unknown, into: string[] = []): string[] {
  if (typeof value === 'string' || typeof value === 'number') {
    into.push(String(value));
  } else if (Array.isArray(value)) {
    for (const item of value) collectStrings(item, into);
  } else if (value && typeof value === 'object') {
    for (const [key, item] of Object.entries(value)) {
      into.push(key);
      collectStrings(item, into);
    }
  }
  return into;
}

const fixtures = Object.entries(ERRORS).map(([path, body]) => ({ path, error: body.error }));

describe('ErrorPanel（T118；US4 #7）', () => {
  it('錯誤 fixture 共 17 個，涵蓋全部專屬說明的錯誤碼', () => {
    expect(fixtures).toHaveLength(17);
    expect(fixtures.map((f) => f.error.code).sort()).toEqual(Object.keys(EXPECTED).sort());
  });

  it.each(fixtures)('$error.code：顯示繁中說明與修正方式，以 role="alert" 宣告', ({ error }) => {
    const expected = EXPECTED[error.code];
    if (!expected) throw new Error(`no expectation for ${error.code}`);
    const wrapper = mount(ErrorPanel, { props: { code: error.code } });
    const alert = wrapper.find('[role="alert"]');
    expect(alert.exists()).toBe(true);
    expect(alert.text()).toContain(expected.title);
    expect(alert.text()).toContain(expected.remedy);
    expect(alert.text()).not.toContain(GENERIC_TITLE);
  });

  it.each(fixtures)('$error.code：不顯示後端 message、request_id 或 details 原值', ({ error }) => {
    const text = mount(ErrorPanel, { props: { code: error.code } }).text();
    expect(text).not.toContain(error.message);
    expect(text).not.toContain(error.request_id);
    expect(text).not.toContain(error.code);
    for (const raw of collectStrings(error.details)) {
      if (/[A-Za-z+:]/.test(raw)) expect(text).not.toContain(raw);
    }
  });

  it('時區錯誤對應到出生地欄；說明不再提「專業設定」（T235；ui-easy-input §5、§6.4）', () => {
    for (const code of ['CAL_TIMEZONE_MISSING', 'CAL_TIMEZONE_INVALID'] as const) {
      expect(ERROR_LABELS[code].field, code).toBe('place');
    }
    for (const { error } of fixtures) {
      const text = mount(ErrorPanel, { props: { code: error.code } }).text();
      expect(text, error.code).not.toContain('專業設定');
    }
    expect(ERROR_LABELS.CAL_UNKNOWN_RULE_SETTING.description).toContain('對照選項');
    expect(ERROR_LABELS.BAZI_UNKNOWN_RULE_SETTING.description).toContain('對照選項');
  });

  it('FR-066 指定語意：重複時刻選較早或較晚、子時選午夜前後、速率限制稍後再試', () => {
    expect(mount(ErrorPanel, { props: { code: 'CAL_AMBIGUOUS_LOCAL_TIME' } }).text()).toMatch(
      /較早.*較晚/,
    );
    expect(mount(ErrorPanel, { props: { code: 'CAL_ZI_HOUR_UNSPECIFIED' } }).text()).toMatch(
      /午夜前.*午夜後/,
    );
    expect(mount(ErrorPanel, { props: { code: 'BAZI_RATE_LIMITED' } }).text()).toContain(
      '稍後再試',
    );
    expect(mount(ErrorPanel, { props: { code: 'CAL_RATE_LIMITED' } }).text()).toContain('稍後再試');
  });

  it.each(['API_INTERNAL', 'API_PAYLOAD_TOO_LARGE', 'SOMETHING_UNKNOWN', null])(
    '%s：顯示通用說明，不顯示代碼原字串',
    (code) => {
      const wrapper = mount(ErrorPanel, { props: { code } });
      expect(wrapper.find('[role="alert"]').text()).toContain(GENERIC_TITLE);
      if (code) expect(wrapper.text()).not.toContain(code);
    },
  );

  it('不回顯使用者輸入的出生資料（金絲雀）', () => {
    const pinia = createPinia();
    setActivePinia(pinia);
    const chart = useChartStore();
    chart.request = CANARY_REQUEST;
    for (const { error } of fixtures) {
      const text = mount(ErrorPanel, {
        props: { code: error.code },
        global: { plugins: [pinia] },
      }).text();
      for (const canary of CANARY_STRINGS) expect(text).not.toContain(canary);
    }
  });
});
