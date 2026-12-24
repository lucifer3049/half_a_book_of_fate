/**
 * 出生資料表單的共用操作（tasks T235～T237；contracts/ui-easy-input.md §1～§5）：只操作畫面，
 * 不讀元件內部狀態。預設值是素材 §18.1 的案例（1990-05-15 10:30、台北、男）。
 */
import type { VueWrapper } from '@vue/test-utils';
import { expect } from 'vitest';
import { must, type Scope } from './us5-support';

export interface BirthEntry {
  readonly date?: string;
  readonly half?: 'am' | 'pm' | null;
  readonly time?: string;
  /** 出生地清單上的完整名稱，例如「台中市」「東京（日本）」；null 表示不選。 */
  readonly place?: string | null;
  readonly gender?: 'male' | 'female' | null;
}

export async function fillBirth(wrapper: VueWrapper, entry: BirthEntry = {}): Promise<void> {
  const {
    date = '19900515',
    half = 'am',
    time = '1030',
    place = '台北市',
    gender = 'male',
  } = entry;
  await must(wrapper, '#birth-date').setValue(date);
  if (wrapper.find('#birth-time').exists()) {
    if (half) await must(wrapper, `input[name="half"][value="${half}"]`).setValue(true);
    await must(wrapper, '#birth-time').setValue(time);
  }
  if (place !== null) await pickPlace(wrapper, place);
  if (gender !== null) {
    await must(wrapper, `input[name="gender"][value="${gender}"]`).setValue(true);
  }
}

export function placeOptions(wrapper: Scope): string[] {
  return wrapper.findAll('#birth-place-listbox [role="option"]').map((option) => option.text());
}

export async function searchPlace(wrapper: Scope, text: string): Promise<void> {
  await must(wrapper, '#birth-place').trigger('focus');
  await must(wrapper, '#birth-place').setValue(text);
}

/** 搜尋後從清單點選。 */
export async function pickPlace(wrapper: Scope, name: string): Promise<void> {
  await searchPlace(wrapper, name);
  const option = wrapper
    .findAll('#birth-place-listbox [role="option"]')
    .find((item) => item.text() === name);
  expect(option, `清單應有「${name}」`).toBeDefined();
  await option!.trigger('mousedown');
}

export async function submitForm(wrapper: Scope): Promise<void> {
  await must(wrapper, 'form').trigger('submit');
}

export function valueOf(wrapper: Scope, selector: string): string {
  return (must(wrapper, selector).element as HTMLInputElement).value;
}

export function isChecked(wrapper: Scope, selector: string): boolean {
  return (must(wrapper, selector).element as HTMLInputElement).checked;
}

/** 四題的單選：設定名稱與值。 */
export function option(setting: string, value: string): string {
  return `input[name="${setting}"][value="${value}"]`;
}

export async function chooseOption(wrapper: Scope, setting: string, value: string): Promise<void> {
  await must(wrapper, option(setting, value)).setValue(true);
}

/** `<details>` 是否展開。 */
export function isOpen(wrapper: Scope, testId: string): boolean {
  return (must(wrapper, `details[data-testid="${testId}"]`).element as HTMLDetailsElement).open;
}
