/**
 * 錯誤碼 → 繁體中文說明、修正方式與對應欄位（tasks T125；FR-066；US4 #6、#7；R-16）。
 *
 * 涵蓋 17 碼：002 端點的 16 碼（12 個曆法領域碼與 4 個 `BAZI_*`），加上 001 專屬的
 * `CAL_RATE_LIMITED`。`API_*` 與未知代碼一律顯示通用說明。文案固定，不帶入任何輸入值
 * （錯誤畫面不得回顯出生資料）。
 */
import type { components } from '../api/schema.gen';

type ErrorCode = components['schemas']['ErrorCode'];

/** 頁面顯示專屬說明的錯誤碼：`ErrorCode` 去掉傳輸層 `API_*`，共 17 碼。 */
export type UiErrorCode = Exclude<ErrorCode, `API_${string}`>;

/**
 * 錯誤可對應的表單欄位。兩項設定（`*_settings`）指專業設定區，其餘與 `BirthForm` 的
 * `BirthFormField` 名稱一致。
 */
export type ErrorField =
  | 'calendar'
  | 'date'
  | 'time'
  | 'zi_part'
  | 'occurrence'
  | 'timezone'
  | 'longitude'
  | 'gender'
  | 'calendar_settings'
  | 'bazi_settings';

export interface ErrorLabel {
  readonly title: string;
  readonly description: string;
  /** 使用者可採取的修正方式。 */
  readonly remedy: string;
  /** 能對應到欄位時標示該欄位；無法對應時為 null。 */
  readonly field: ErrorField | null;
}

const RATE_LIMIT_REMEDY = '請稍後再試。';

export const ERROR_LABELS: Readonly<Record<UiErrorCode, ErrorLabel>> = {
  CAL_TIMEZONE_MISSING: {
    title: '請選擇出生地時區',
    description: '排盤需要出生地的時區。',
    remedy: '請選擇出生地。找不到時，可在專業設定直接選時區。',
    field: 'timezone',
  },
  CAL_TIMEZONE_INVALID: {
    title: '無法辨識這個時區',
    description: '送出的時區不在支援的清單中。',
    remedy: '請從時區清單重新選擇。',
    field: 'timezone',
  },
  CAL_INVALID_DATETIME: {
    title: '日期或時間不正確',
    description: '這個日期或時間不存在，或格式不正確。',
    remedy: '請檢查出生年、月、日與時間。',
    field: 'date',
  },
  CAL_YEAR_OUT_OF_RANGE: {
    title: '年份超出支援範圍',
    description: '目前支援 1900 年至 2100 年之間的出生日期。',
    remedy: '請確認出生年份。',
    field: 'date',
  },
  CAL_NONEXISTENT_LOCAL_TIME: {
    title: '出生地沒有這個時刻',
    description: '這個時刻在出生地因夏令時間或時區調整被跳過，當地鐘錶沒有出現過。',
    remedy: '請確認出生時間，改填當時鐘錶上實際的時間。',
    field: 'time',
  },
  CAL_AMBIGUOUS_LOCAL_TIME: {
    title: '這個時刻在出生地出現兩次',
    description: '出生地在夏令時間結束時把鐘錶撥回，這個時刻出現了兩次。',
    remedy: '請選擇出生在較早的一次，還是較晚的一次。',
    field: 'occurrence',
  },
  CAL_INVALID_LUNAR_DATE: {
    title: '農曆日期不存在',
    description: '該年沒有這個農曆月份或日期，例如沒有這個閏月，或該月沒有三十日。',
    remedy: '請確認農曆月、日，以及是否為閏月。',
    field: 'date',
  },
  CAL_UNKNOWN_RULE_SETTING: {
    title: '無法辨識曆法設定',
    description: '專業設定中的曆法設定有無法辨識的項目或值。',
    remedy: '請在專業設定重新選擇曆法設定。',
    field: 'calendar_settings',
  },
  CAL_LONGITUDE_REQUIRED: {
    title: '採用真太陽時需要經度',
    description: '真太陽時要用出生地經度校正。',
    remedy: '請填寫出生地經度，或關閉真太陽時。',
    field: 'longitude',
  },
  CAL_LONGITUDE_INVALID: {
    title: '經度不正確',
    description: '經度須是 −180 到 180 之間的數字。',
    remedy: '請重新填寫出生地經度。',
    field: 'longitude',
  },
  CAL_ZI_HOUR_UNSPECIFIED: {
    title: '子時需要指明午夜前後',
    description: '子時跨越午夜，午夜前（晚子時）與午夜後（早子時）的日柱可能不同。',
    remedy: '請選擇出生在午夜前，還是午夜後。',
    field: 'zi_part',
  },
  CAL_INSUFFICIENT_INPUT: {
    title: '出生資料不足',
    description: '排盤至少需要出生年、月、日。',
    remedy: '請補齊出生年、月、日。',
    field: 'date',
  },
  CAL_RATE_LIMITED: {
    title: '請求太頻繁',
    description: '短時間內送出的請求太多，暫時無法處理。',
    remedy: RATE_LIMIT_REMEDY,
    field: null,
  },
  BAZI_GENDER_REQUIRED: {
    title: '請選擇性別',
    description: '性別必填，只用來決定大運順逆。',
    remedy: '請在「性別」選擇男或女。',
    field: 'gender',
  },
  BAZI_GENDER_INVALID: {
    title: '性別不正確',
    description: '性別只能是男或女，只用來決定大運順逆。',
    remedy: '請重新選擇性別。',
    field: 'gender',
  },
  BAZI_UNKNOWN_RULE_SETTING: {
    title: '無法辨識流派設定',
    description: '專業設定中的八字流派設定有無法辨識的項目或值。',
    remedy: '請在專業設定重新選擇流派設定。',
    field: 'bazi_settings',
  },
  BAZI_RATE_LIMITED: {
    title: '排盤請求太頻繁',
    description: '短時間內送出的排盤請求太多，暫時無法處理。',
    remedy: RATE_LIMIT_REMEDY,
    field: null,
  },
};

/** `API_*`、未知代碼與無法解析的錯誤回應共用的通用說明。 */
export const GENERIC_ERROR_LABEL: ErrorLabel = {
  title: '暫時無法完成排盤',
  description: '系統暫時無法處理這次請求。',
  remedy: '請稍後再試；若持續發生，請重新整理頁面後再填寫一次。',
  field: null,
};

/** `CAL_LONGITUDE_REQUIRED` 而表單上已有還沒送出的經度時，取代該碼的修正方式。 */
export const LONGITUDE_NOT_SENT_REMEDY =
  '上次送出時沒有經度；表單現在已經有了，請按「排出八字」重新排盤，或關閉真太陽時。';

/** `CAL_AMBIGUOUS_LOCAL_TIME` 而表單的出生資料已改過、選項已收起時，取代該碼的修正方式。 */
export const BIRTH_DATA_CHANGED_REMEDY =
  '這是上次送出的出生資料的問題；表單已經改過了，請按「排出八字」重新排盤。';

export function isUiErrorCode(code: string): code is UiErrorCode {
  return Object.hasOwn(ERROR_LABELS, code);
}

/** 依錯誤碼取說明；`API_*`、未知代碼、空值一律回傳通用說明。 */
export function errorLabel(code: string | null | undefined): ErrorLabel {
  return code != null && isUiErrorCode(code) ? ERROR_LABELS[code] : GENERIC_ERROR_LABEL;
}
