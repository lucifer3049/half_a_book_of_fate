/**
 * T207（PlacePicker）：出生地選單（FR-056、FR-067；US9 #2、#5；SC-024；
 * contracts/ui-simplified-page.md §2）。
 *
 * 以 BirthForm 掛載，才驗得到「選地點 → 帶入時區與經度 → 專業設定修改 → 重新選地點」的整段行為。
 * 文案抄自契約 §2；台中市 120.68、台北市 121.53 是 `places.ts` 檔頭記錄的代表經度，另手寫在此。
 */
import { mount, type VueWrapper } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import BirthForm from '../../src/components/bazi/BirthForm.vue';
import { must, squash } from './us5-support';

const NO_MATCH = '清單目前只有台灣縣市。其他地點請在專業設定選時區並填經度。';

let mounted: VueWrapper[] = [];

beforeEach(() => {
  setActivePinia(createPinia());
});

afterEach(() => {
  for (const wrapper of mounted) wrapper.unmount();
  mounted = [];
});

function mountForm() {
  const wrapper = mount(BirthForm, { attachTo: document.body });
  mounted.push(wrapper);
  return wrapper;
}

function input(wrapper: VueWrapper) {
  return must(wrapper, '#birth-place');
}

function valueOf(wrapper: VueWrapper, selector: string): string {
  return (must(wrapper, selector).element as HTMLInputElement).value;
}

function options(wrapper: VueWrapper): string[] {
  return wrapper.findAll('#birth-place-listbox [role="option"]').map((option) => option.text());
}

async function search(wrapper: VueWrapper, text: string): Promise<void> {
  await input(wrapper).trigger('focus');
  await input(wrapper).setValue(text);
}

async function pick(wrapper: VueWrapper, name: string): Promise<void> {
  await search(wrapper, name);
  const option = wrapper
    .findAll('#birth-place-listbox [role="option"]')
    .find((item) => item.text() === name);
  expect(option, `清單應有「${name}」`).toBeDefined();
  await option!.trigger('mousedown');
}

function summary(wrapper: VueWrapper): string {
  return squash(must(wrapper, '[data-testid="place-summary"]').text());
}

describe('PlacePicker（T207；FR-056）', () => {
  it('不預選；一開始沒有時區與經度的說明', () => {
    const wrapper = mountForm();
    expect(valueOf(wrapper, '#birth-place')).toBe('');
    expect(wrapper.find('[data-testid="place-summary"]').exists()).toBe(false);
  });

  it('選台中市：帶入時區與代表經度，並寫明是縣市代表值', async () => {
    const wrapper = mountForm();
    await pick(wrapper, '台中市');
    expect(valueOf(wrapper, '#birth-place')).toBe('台中市');
    expect(summary(wrapper)).toBe('時區：台北（台灣）｜經度：120.68°E（縣市代表值）');
    expect(valueOf(wrapper, '#birth-timezone')).toBe('台北（台灣）');
    expect(valueOf(wrapper, '#birth-longitude')).toBe('120.68');
  });

  it('輸入完整名稱（含「臺」與舊縣名）不必再點選', async () => {
    const wrapper = mountForm();
    await search(wrapper, '臺中縣');
    expect(summary(wrapper)).toContain('經度：120.68°E（縣市代表值）');
  });

  it('「新竹」列出縣與市兩個選項，不代選', async () => {
    const wrapper = mountForm();
    await search(wrapper, '新竹');
    expect(options(wrapper).sort()).toEqual(['新竹市', '新竹縣'].sort());
    await input(wrapper).trigger('blur');
    expect(wrapper.find('[data-testid="place-summary"]').exists()).toBe(false);
  });

  it('在專業設定改經度：顯示修改後的值，不再寫「縣市代表值」', async () => {
    const wrapper = mountForm();
    await pick(wrapper, '台中市');
    await must(wrapper, '#birth-longitude').setValue('120.9');
    expect(summary(wrapper)).toBe('時區：台北（台灣）｜經度：120.9°E');
  });

  it('在專業設定改時區與西經：顯示修改後的值', async () => {
    const wrapper = mountForm();
    await pick(wrapper, '台中市');
    await must(wrapper, '#birth-timezone').setValue('紐約（美國）');
    await must(wrapper, '#birth-longitude').setValue('-74.01');
    expect(summary(wrapper)).toBe('時區：紐約（美國）｜經度：74.01°W');
  });

  it('重新選地點：以新地點為準，恢復「縣市代表值」', async () => {
    const wrapper = mountForm();
    await pick(wrapper, '台中市');
    await must(wrapper, '#birth-longitude').setValue('120.9');
    await pick(wrapper, '台北市');
    expect(summary(wrapper)).toBe('時區：台北（台灣）｜經度：121.53°E（縣市代表值）');
    expect(valueOf(wrapper, '#birth-longitude')).toBe('121.53');
  });

  describe('再選同一個地點與離開欄位（QA16-002）', () => {
    /** 選台中市之後，把經度改成 119，並清空時區。 */
    async function formWithManualEdits() {
      const wrapper = mountForm();
      await pick(wrapper, '台中市');
      await must(wrapper, '#birth-longitude').setValue('119');
      await must(wrapper, '#birth-timezone').setValue('');
      return wrapper;
    }

    it('時區清空後，說明寫「未選」，不留空白', async () => {
      const wrapper = await formWithManualEdits();
      expect(summary(wrapper)).toBe('時區：未選｜經度：119°E');
    });

    async function chooseByMouse(wrapper: VueWrapper): Promise<void> {
      await input(wrapper).trigger('focus');
      await must(wrapper, '#birth-place-listbox [role="option"]').trigger('mousedown');
    }

    async function chooseByKeyboard(wrapper: VueWrapper): Promise<void> {
      await input(wrapper).trigger('focus');
      await input(wrapper).trigger('keydown', { key: 'Enter' });
    }

    it.each([
      ['滑鼠', chooseByMouse],
      ['鍵盤', chooseByKeyboard],
    ] as const)('用%s從清單再選一次：重新帶入時區與代表經度', async (_, choose) => {
      const wrapper = await formWithManualEdits();
      expect(options(wrapper)).toEqual([]);
      await choose(wrapper);
      expect(valueOf(wrapper, '#birth-place')).toBe('台中市');
      expect(summary(wrapper)).toBe('時區：台北（台灣）｜經度：120.68°E（縣市代表值）');
      expect(valueOf(wrapper, '#birth-longitude')).toBe('120.68');
    });

    it('只是經過欄位：手動改過的時區與經度都不動', async () => {
      const wrapper = await formWithManualEdits();
      await input(wrapper).trigger('focus');
      await input(wrapper).trigger('blur');
      expect(valueOf(wrapper, '#birth-timezone')).toBe('');
      expect(valueOf(wrapper, '#birth-longitude')).toBe('119');
    });

    async function typeAndLeave(wrapper: VueWrapper, text: string): Promise<void> {
      await search(wrapper, text);
      await input(wrapper).trigger('blur');
    }

    it('輸入「台中」離開，自動選定的還是台中市：保留手動改的經度，只補空白的時區', async () => {
      const wrapper = await formWithManualEdits();
      await typeAndLeave(wrapper, '台中');
      expect(valueOf(wrapper, '#birth-place')).toBe('台中市');
      expect(summary(wrapper)).toBe('時區：台北（台灣）｜經度：119°E');
    });

    it('自動選定的還是台中市：手動改的時區也保留', async () => {
      const wrapper = mountForm();
      await pick(wrapper, '台中市');
      await must(wrapper, '#birth-timezone').setValue('紐約（美國）');
      await typeAndLeave(wrapper, '台中');
      expect(summary(wrapper)).toBe('時區：紐約（美國）｜經度：120.68°E');
    });

    it('輸入「高雄」離開，自動選定另一個地點：整組換成高雄市的時區與經度（CODE16-008）', async () => {
      const wrapper = await formWithManualEdits();
      await typeAndLeave(wrapper, '高雄');
      expect(valueOf(wrapper, '#birth-place')).toBe('高雄市');
      expect(summary(wrapper)).toBe('時區：台北（台灣）｜經度：120.31°E（縣市代表值）');
    });

    it('改過另一個地點後，再輸入「台中」也是整組帶入（CODE16-008）', async () => {
      const wrapper = await formWithManualEdits();
      await typeAndLeave(wrapper, '高雄');
      await must(wrapper, '#birth-longitude').setValue('119');
      await typeAndLeave(wrapper, '台中');
      expect(summary(wrapper)).toBe('時區：台北（台灣）｜經度：120.68°E（縣市代表值）');
    });

    /** 清空欄位後手動填紐約與 −74；選定的地點與它帶入的值都已清掉。 */
    async function clearPlaceThenEdit(wrapper: VueWrapper, leavesField: boolean): Promise<void> {
      await pick(wrapper, '台中市');
      await search(wrapper, '');
      if (leavesField) await input(wrapper).trigger('blur');
      await must(wrapper, '#birth-timezone').setValue('紐約（美國）');
      await must(wrapper, '#birth-longitude').setValue('-74');
    }

    it('清空出生地並離開後，再輸入同一個地點：整組帶入（CODE16-010、QA16-014）', async () => {
      const wrapper = mountForm();
      await clearPlaceThenEdit(wrapper, true);
      await typeAndLeave(wrapper, '台中');
      expect(summary(wrapper)).toBe('時區：台北（台灣）｜經度：120.68°E（縣市代表值）');
    });

    it('還在欄位裡，清空後重打同一個地點：保留手動修改', async () => {
      const wrapper = mountForm();
      await clearPlaceThenEdit(wrapper, false);
      await typeAndLeave(wrapper, '台中');
      expect(summary(wrapper)).toBe('時區：紐約（美國）｜經度：74°W');
    });

    it.each(['台中', '台中市'])(
      '先填紐約與 −74，再輸入「%s」離開：送出的都是台中市的時區與經度（CODE16-008、QA16-012）',
      async (text) => {
        const wrapper = mountForm();
        await must(wrapper, '#birth-timezone').setValue('紐約（美國）');
        await must(wrapper, '#birth-longitude').setValue('-74');
        await typeAndLeave(wrapper, text);
        expect(summary(wrapper)).toBe('時區：台北（台灣）｜經度：120.68°E（縣市代表值）');

        await must(wrapper, '#birth-year').setValue('1988');
        await must(wrapper, '#birth-month').setValue('4');
        await must(wrapper, '#birth-day').setValue('25');
        await must(wrapper, '#birth-time').setValue('06:30');
        await must(wrapper, 'input[name="gender"][value="male"]').setValue(true);
        await must(wrapper, 'form').trigger('submit');
        expect(wrapper.findComponent(BirthForm).emitted('submit')![0]![0]).toMatchObject({
          timezone: 'Asia/Taipei',
          longitude: 120.68,
        });
      },
    );
  });

  describe('打的字符合好幾個縣市（QA16-004）', () => {
    async function submitWithPlace(text: string) {
      const wrapper = mountForm();
      await search(wrapper, text);
      await input(wrapper).trigger('blur');
      await must(wrapper, 'form').trigger('submit');
      return wrapper;
    }

    it.each([
      ['台北', 2],
      ['臺北', 2],
      ['新竹', 2],
      // 基隆、台北、新北、桃園、新竹、台中、嘉義、台南、高雄；別名都沒有「市」。
      ['市', 9],
    ])('「%s」：不代選，說明有 %i 個符合並請從清單選', async (text, count) => {
      const wrapper = await submitWithPlace(text);
      expect(wrapper.find('[data-testid="place-summary"]').exists()).toBe(false);
      expect(valueOf(wrapper, '#birth-place')).toBe(text);
      const error = must(wrapper, '#birth-place-error').text();
      expect(error).toBe(`有 ${count} 個符合的縣市，請從清單選一個。`);
      expect(input(wrapper).attributes('aria-describedby')).toContain('birth-place-error');
    });

    it('改了輸入的字，舊的筆數就不再顯示', async () => {
      const wrapper = await submitWithPlace('台北');
      await search(wrapper, '高');
      expect(wrapper.find('#birth-place-error').exists()).toBe(false);
    });

    it('沒有符合的縣市：仍指引專業設定', async () => {
      const wrapper = await submitWithPlace('東京');
      expect(must(wrapper, '#birth-place-error').text()).toBe(
        '請選擇出生地。找不到時，可在專業設定直接選時區。',
      );
    });
  });

  it('清掉地點：由地點帶入的時區與經度一併清掉', async () => {
    const wrapper = mountForm();
    await pick(wrapper, '台中市');
    await input(wrapper).setValue('');
    expect(valueOf(wrapper, '#birth-timezone')).toBe('');
    expect(valueOf(wrapper, '#birth-longitude')).toBe('');
  });

  it('找不到：說明清單範圍，按鈕展開專業設定並移到時區欄', async () => {
    const wrapper = mountForm();
    await search(wrapper, '東京');
    expect(options(wrapper)).toEqual([]);
    const note = must(wrapper, '[data-testid="place-no-match"]');
    expect(squash(note.text())).toContain(NO_MATCH);
    const settings = must(wrapper, 'details[data-testid="pro-settings"]');
    expect((settings.element as HTMLDetailsElement).open).toBe(false);
    await must(note, 'button[type="button"]').trigger('click');
    await wrapper.vm.$nextTick();
    expect((settings.element as HTMLDetailsElement).open).toBe(true);
    expect(document.activeElement?.id).toBe('birth-timezone');
  });

  it('專業設定的經度欄下寫明 GeoNames 出處', () => {
    const wrapper = mountForm();
    const field = must(wrapper, '[data-testid="pro-settings"] [data-field="longitude"]');
    expect(squash(field.text())).toContain('縣市代表經度取自GeoNames（CCBY4.0）');
  });
});

describe('PlacePicker 的 combobox（T207；FR-067）', () => {
  it('標籤、角色與展開狀態', async () => {
    const wrapper = mountForm();
    const combobox = input(wrapper);
    expect(must(wrapper, 'label[for="birth-place"]').text()).not.toBe('');
    expect(combobox.attributes('role')).toBe('combobox');
    expect(combobox.attributes('aria-autocomplete')).toBe('list');
    expect(combobox.attributes('aria-expanded')).toBe('false');
    await combobox.trigger('focus');
    expect(combobox.attributes('aria-expanded')).toBe('true');
    expect(combobox.attributes('aria-controls')).toBe('birth-place-listbox');
    expect(must(wrapper, '#birth-place-listbox').attributes('role')).toBe('listbox');
    expect(options(wrapper)).toHaveLength(22);
  });

  it('方向鍵移動、Enter 選取、Escape 收起', async () => {
    const wrapper = mountForm();
    const combobox = input(wrapper);
    await search(wrapper, '嘉義');
    await combobox.trigger('keydown', { key: 'ArrowDown' });
    const active = combobox.attributes('aria-activedescendant');
    expect(active).toBeTruthy();
    const name = must(wrapper, `#${active}`).text();
    await combobox.trigger('keydown', { key: 'Enter' });
    expect(valueOf(wrapper, '#birth-place')).toBe(name);
    expect(combobox.attributes('aria-expanded')).toBe('false');

    await combobox.trigger('keydown', { key: 'ArrowDown' });
    expect(combobox.attributes('aria-expanded')).toBe('true');
    await combobox.trigger('keydown', { key: 'Escape' });
    expect(combobox.attributes('aria-expanded')).toBe('false');
    expect(valueOf(wrapper, '#birth-place')).toBe(name);
  });
});
