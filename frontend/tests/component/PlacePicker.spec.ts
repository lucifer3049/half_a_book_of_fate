/**
 * T207（PlacePicker）：出生地選單（FR-056、FR-067；US9 #2、#5；SC-024）。
 * T236 改寫（contracts/ui-easy-input.md §5）：縣市與國外城市同一個清單，沒有獨立的時區欄。
 *
 * 以 BirthForm 掛載，才驗得到「選地點 → 帶入時區與經度 → 對照選項修改 → 重新選地點 → 送出」的整段
 * 行為。文案抄自契約 §5；台中市 120.68、台北市 121.53、高雄市 120.31 是 `places.ts` 檔頭記錄的代表
 * 經度，另手寫在此。
 */
import { mount, type VueWrapper } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import BirthForm from '../../src/components/bazi/BirthForm.vue';
import {
  chooseOption,
  chooseTime,
  fillBirth,
  pickPlace,
  placeOptions as options,
  searchPlace as search,
  submitForm,
  valueOf,
} from './birth-form-support';
import { must, squash } from './us5-support';

type BaziChartRequest = components['schemas']['BaziChartRequest'];

const NO_MATCH = '清單沒有這個地方。請改選同一個國家、時區相同的城市，例如大阪可選東京。';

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

/** 選了「換成太陽時間」的表單：經度欄一直看得到。 */
async function formWithLongitude() {
  const wrapper = mountForm();
  await chooseTime(wrapper, '1030');
  await chooseOption(wrapper, 'true_solar_time', 'on');
  return wrapper;
}

function input(wrapper: VueWrapper) {
  return must(wrapper, '#birth-place');
}

function summary(wrapper: VueWrapper): string {
  return squash(must(wrapper, '[data-testid="place-summary"]').text());
}

async function typeAndLeave(wrapper: VueWrapper, text: string): Promise<void> {
  await search(wrapper, text);
  await input(wrapper).trigger('blur');
}

/** 補齊其他欄位後送出，回傳請求。 */
async function submitted(wrapper: VueWrapper): Promise<BaziChartRequest> {
  await fillBirth(wrapper, { place: null });
  await submitForm(wrapper);
  const sent = wrapper.emitted('submit') ?? [];
  expect(sent).toHaveLength(1);
  return sent[0]![0] as BaziChartRequest;
}

describe('PlacePicker（T207、T236；FR-056）', () => {
  it('不預選；一開始沒有「時差已自動處理」的說明', () => {
    const wrapper = mountForm();
    expect(valueOf(wrapper, '#birth-place')).toBe('');
    expect(wrapper.find('[data-testid="place-summary"]').exists()).toBe(false);
  });

  it('選台中市：說明時差已自動處理，送出時區與代表經度', async () => {
    const wrapper = mountForm();
    await pickPlace(wrapper, '台中市');
    expect(valueOf(wrapper, '#birth-place')).toBe('台中市');
    expect(summary(wrapper)).toBe('✓台中市｜時差已自動處理');
    expect(await submitted(wrapper)).toMatchObject({ timezone: 'Asia/Taipei', longitude: 120.68 });
  });

  it('選東京：帶入時區，沒有經度；請求不含城市名', async () => {
    const wrapper = mountForm();
    await search(wrapper, '東京');
    expect(options(wrapper)).toEqual(['東京（日本）']);
    await pickPlace(wrapper, '東京（日本）');
    expect(summary(wrapper)).toBe('✓東京（日本）｜時差已自動處理');
    const request = await submitted(wrapper);
    expect(request).toMatchObject({ timezone: 'Asia/Tokyo', longitude: null });
    expect(JSON.stringify(request)).not.toMatch(/東京|日本/);
  });

  it('輸入完整名稱（含「臺」與舊縣名）不必再點選', async () => {
    const wrapper = mountForm();
    await search(wrapper, '臺中縣');
    expect(summary(wrapper)).toContain('台中市');
    expect((await submitted(wrapper)).longitude).toBe(120.68);
  });

  it('「新竹」列出縣與市兩個選項，不代選', async () => {
    const wrapper = mountForm();
    await search(wrapper, '新竹');
    expect(options(wrapper).sort()).toEqual(['新竹市', '新竹縣'].sort());
    await input(wrapper).trigger('blur');
    expect(wrapper.find('[data-testid="place-summary"]').exists()).toBe(false);
  });

  it('只打城市的一部分就離開：不代選', async () => {
    const wrapper = mountForm();
    await typeAndLeave(wrapper, '紐');
    expect(wrapper.find('[data-testid="place-summary"]').exists()).toBe(false);
    expect(valueOf(wrapper, '#birth-place')).toBe('紐');
  });

  it.each([
    ['東京', '東京（日本）'],
    ['日本', '東京（日本）'],
  ])('打完「%s」離開：採用%s', async (text, name) => {
    const wrapper = mountForm();
    await typeAndLeave(wrapper, text);
    expect(valueOf(wrapper, '#birth-place')).toBe(name);
    expect(summary(wrapper)).toContain(name);
  });

  it('在對照選項改經度：送出修改後的值', async () => {
    const wrapper = await formWithLongitude();
    await pickPlace(wrapper, '台中市');
    expect(valueOf(wrapper, '#birth-longitude')).toBe('120.68');
    await must(wrapper, '#birth-longitude').setValue('120.9');
    expect((await submitted(wrapper)).longitude).toBe(120.9);
  });

  it('重新選地點：以新地點為準，恢復代表值', async () => {
    const wrapper = await formWithLongitude();
    await pickPlace(wrapper, '台中市');
    await must(wrapper, '#birth-longitude').setValue('120.9');
    await pickPlace(wrapper, '台北市');
    expect(valueOf(wrapper, '#birth-longitude')).toBe('121.53');
  });

  it('改選城市：手動改過的經度也清空', async () => {
    const wrapper = await formWithLongitude();
    await pickPlace(wrapper, '台中市');
    await must(wrapper, '#birth-longitude').setValue('120.9');
    await pickPlace(wrapper, '東京（日本）');
    expect(valueOf(wrapper, '#birth-longitude')).toBe('');
  });

  describe('再選同一個地點與離開欄位（QA16-002）', () => {
    /** 選台中市之後，把經度改成 119。 */
    async function formWithManualEdits() {
      const wrapper = await formWithLongitude();
      await pickPlace(wrapper, '台中市');
      await must(wrapper, '#birth-longitude').setValue('119');
      return wrapper;
    }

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
    ] as const)('用%s從清單再選一次：重新帶入代表經度', async (_, choose) => {
      const wrapper = await formWithManualEdits();
      expect(options(wrapper)).toEqual([]);
      await choose(wrapper);
      expect(valueOf(wrapper, '#birth-place')).toBe('台中市');
      expect(valueOf(wrapper, '#birth-longitude')).toBe('120.68');
    });

    it('只是經過欄位：手動改過的經度不動', async () => {
      const wrapper = await formWithManualEdits();
      await input(wrapper).trigger('focus');
      await input(wrapper).trigger('blur');
      expect(valueOf(wrapper, '#birth-longitude')).toBe('119');
    });

    it('輸入「台中」離開，自動選定的還是台中市：保留手動改的經度', async () => {
      const wrapper = await formWithManualEdits();
      await typeAndLeave(wrapper, '台中');
      expect(valueOf(wrapper, '#birth-place')).toBe('台中市');
      expect(valueOf(wrapper, '#birth-longitude')).toBe('119');
      expect(await submitted(wrapper)).toMatchObject({ timezone: 'Asia/Taipei', longitude: 119 });
    });

    it('刪成「台」再打完「台中市」：保留手動改的經度（CODE17-006）', async () => {
      const wrapper = await formWithManualEdits();
      await search(wrapper, '台');
      await typeAndLeave(wrapper, '台中市');
      expect(summary(wrapper)).toContain('台中市');
      expect(valueOf(wrapper, '#birth-longitude')).toBe('119');
      expect(await submitted(wrapper)).toMatchObject({ timezone: 'Asia/Taipei', longitude: 119 });
    });

    it('輸入「高雄」離開，自動選定另一個地點：換成高雄市的經度（CODE16-008）', async () => {
      const wrapper = await formWithManualEdits();
      await typeAndLeave(wrapper, '高雄');
      expect(valueOf(wrapper, '#birth-place')).toBe('高雄市');
      expect(valueOf(wrapper, '#birth-longitude')).toBe('120.31');
    });

    it('改過另一個地點後，再輸入「台中」也是整組帶入（CODE16-008）', async () => {
      const wrapper = await formWithManualEdits();
      await typeAndLeave(wrapper, '高雄');
      await must(wrapper, '#birth-longitude').setValue('119');
      await typeAndLeave(wrapper, '台中');
      expect(valueOf(wrapper, '#birth-longitude')).toBe('120.68');
    });

    /** 清空欄位後手動填 −74；選定的地點與它帶入的值都已清掉。 */
    async function clearPlaceThenEdit(wrapper: VueWrapper, leavesField: boolean): Promise<void> {
      await pickPlace(wrapper, '台中市');
      await search(wrapper, '');
      if (leavesField) await input(wrapper).trigger('blur');
      await must(wrapper, '#birth-longitude').setValue('-74');
    }

    it('清空出生地並離開後，再輸入同一個地點：整組帶入（CODE16-010、QA16-014）', async () => {
      const wrapper = await formWithLongitude();
      await clearPlaceThenEdit(wrapper, true);
      await typeAndLeave(wrapper, '台中');
      expect(valueOf(wrapper, '#birth-longitude')).toBe('120.68');
    });

    it('還在欄位裡，清空後重打同一個地點：保留手動修改', async () => {
      const wrapper = await formWithLongitude();
      await clearPlaceThenEdit(wrapper, false);
      await typeAndLeave(wrapper, '台中');
      expect(valueOf(wrapper, '#birth-longitude')).toBe('-74');
      expect(summary(wrapper)).toContain('台中市');
    });

    it.each(['台中', '台中市'])(
      '先選紐約並填 −74，再輸入「%s」離開：送出的都是台中市的時區與經度（CODE16-008、QA16-012）',
      async (text) => {
        const wrapper = await formWithLongitude();
        await pickPlace(wrapper, '紐約（美國）');
        await must(wrapper, '#birth-longitude').setValue('-74');
        await typeAndLeave(wrapper, text);
        expect(await submitted(wrapper)).toMatchObject({
          timezone: 'Asia/Taipei',
          longitude: 120.68,
        });
      },
    );
  });

  describe('打的字符合好幾個地點（QA16-004）', () => {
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
      ['台灣', 22],
      // 九個現行市名（別名都沒有「市」），加上自由市、墨西哥市、胡志明市。
      ['市', 12],
      // 奧克蘭與查坦群島（timezones.spec.ts）。
      ['紐西蘭', 2],
    ])('「%s」：不代選，說明有 %i 個符合並請從清單選', async (text, count) => {
      const wrapper = await submitWithPlace(text);
      expect(wrapper.find('[data-testid="place-summary"]').exists()).toBe(false);
      expect(valueOf(wrapper, '#birth-place')).toBe(text);
      const error = must(wrapper, '#birth-place-error').text();
      expect(error).toBe(`有 ${count} 個符合的地點，請從清單選一個。`);
      expect(input(wrapper).attributes('aria-describedby')).toContain('birth-place-error');
    });

    it('離開欄位就說明有幾個符合，不必等送出；改了字就消失（QA S-5）', async () => {
      const wrapper = mountForm();
      await search(wrapper, '台北');
      expect(wrapper.find('#birth-place-error').exists()).toBe(false);
      await input(wrapper).trigger('blur');
      expect(must(wrapper, '#birth-place-error').text()).toBe(
        '有 2 個符合的地點，請從清單選一個。',
      );
      await search(wrapper, '台北市');
      expect(wrapper.find('#birth-place-error').exists()).toBe(false);
    });

    it.each(['', '洛杉', '大阪', '台中'])(
      '「%s」離開欄位：沒有好幾個符合，不顯示錯誤（QA S-5）',
      async (text) => {
        const wrapper = mountForm();
        await typeAndLeave(wrapper, text);
        expect(wrapper.find('#birth-place-error').exists()).toBe(false);
      },
    );

    it('改了輸入的字，舊的筆數就不再顯示', async () => {
      const wrapper = await submitWithPlace('台北');
      must(wrapper, '#birth-place-error');
      await search(wrapper, '高');
      expect(wrapper.find('#birth-place-error').exists()).toBe(false);
    });

    it('沒有符合的地點：說明改選哪裡，並要求選擇', async () => {
      const wrapper = await submitWithPlace('大阪');
      expect(must(wrapper, '#birth-place-error').text()).toBe('請選擇出生地。');
      expect(squash(must(wrapper, '[data-testid="place-no-match"]').text())).toBe(NO_MATCH);
    });
  });

  it('清掉地點：由地點帶入的經度一併清掉', async () => {
    const wrapper = await formWithLongitude();
    await pickPlace(wrapper, '台中市');
    expect(valueOf(wrapper, '#birth-longitude')).toBe('120.68');
    await input(wrapper).setValue('');
    expect(valueOf(wrapper, '#birth-longitude')).toBe('');
  });

  it('找不到：說明改選同一個國家、時區相同的城市，並與欄位相連', async () => {
    const wrapper = mountForm();
    await search(wrapper, '大阪');
    expect(options(wrapper)).toEqual([]);
    const note = must(wrapper, '[data-testid="place-no-match"]');
    expect(squash(note.text())).toBe(NO_MATCH);
    expect(input(wrapper).attributes('aria-describedby')).toContain(note.attributes('id'));
  });

  it('對照選項最下方寫明 GeoNames 出處，不必先選太陽時間', () => {
    const wrapper = mountForm();
    const settings = must(wrapper, '[data-testid="pro-settings"]');
    expect(squash(settings.text())).toMatch(/縣市代表經度取自GeoNames（CCBY4.0）$/);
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

  it('在清單上按滑鼠（例如拖曳捲軸）不移走焦點，清單才不會收起（QA-002）', async () => {
    const wrapper = mountForm();
    await input(wrapper).trigger('focus');
    const list = must(wrapper, '#birth-place-listbox');
    expect(list.attributes('tabindex')).toBe('-1');
    const event = new MouseEvent('mousedown', { bubbles: true, cancelable: true });
    list.element.dispatchEvent(event);
    expect(event.defaultPrevented).toBe(true);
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
