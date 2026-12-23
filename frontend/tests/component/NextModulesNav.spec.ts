/**
 * T118（NextModulesNav）：「接著看」的其他模組導覽位置（FR-058；SC-015；R-16）。
 *
 * 紫微斗數與元辰宮標「尚未開放」，且不可點（不是連結或按鈕，也不可聚焦）。
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import NextModulesNav from '../../src/components/bazi/NextModulesNav.vue';

describe('NextModulesNav（T118）', () => {
  it('以「接著看」為名的導覽區塊列出紫微斗數與元辰宮', () => {
    const wrapper = mount(NextModulesNav);
    const nav = wrapper.find('nav');
    expect(nav.exists()).toBe(true);
    expect(nav.attributes('aria-label')).toBe('接著看');
    const items = nav.findAll('[data-module]');
    expect(items.map((item) => item.attributes('data-module'))).toEqual(['ziwei', 'yuanchen']);
    expect(items[0]!.text()).toContain('紫微斗數');
    expect(items[1]!.text()).toContain('元辰宮');
  });

  it('兩者都標「尚未開放」並標為停用', () => {
    const items = mount(NextModulesNav).findAll('[data-module]');
    for (const item of items) {
      expect(item.text()).toContain('尚未開放');
      expect(item.attributes('aria-disabled')).toBe('true');
    }
  });

  it('不可點：沒有連結、按鈕或可聚焦元素', () => {
    const wrapper = mount(NextModulesNav);
    expect(
      wrapper.find('a, button, [href], [tabindex], [role="link"], [role="button"]').exists(),
    ).toBe(false);
  });
});
