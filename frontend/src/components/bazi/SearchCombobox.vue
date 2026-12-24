<script setup lang="ts">
/**
 * 可搜尋的下拉選單（tasks T113、T217；FR-056、FR-067）：出生地與時區共用。只管輸入、清單與鍵盤；
 * 要列出哪些選項、選了代表什麼，由使用它的欄位決定。
 */
import { computed, ref } from 'vue';

export interface ComboboxOption {
  readonly key: string;
  readonly label: string;
}

const props = defineProps<{
  id: string;
  /** 清單的名稱，供輔助科技讀取。 */
  listLabel: string;
  options: readonly ComboboxOption[];
  selectedKey?: string | undefined;
  placeholder?: string;
  /** 沒有選項時在清單內顯示；不給就不展開清單。 */
  emptyText?: string;
  invalid?: boolean;
  describedBy?: string | undefined;
  disabled?: boolean;
}>();

const emit = defineEmits<{ select: [key: string]; blur: [] }>();

const query = defineModel<string>({ required: true });

const isOpen = ref(false);
const activeIndex = ref(-1);

const listboxId = computed(() => `${props.id}-listbox`);
const isListShown = computed(
  () => isOpen.value && (props.options.length > 0 || props.emptyText !== undefined),
);

function optionId(index: number): string {
  return `${props.id}-option-${index}`;
}

function close(): void {
  isOpen.value = false;
  activeIndex.value = -1;
}

function onInput(event: Event): void {
  query.value = (event.target as HTMLInputElement).value;
  isOpen.value = true;
  activeIndex.value = -1;
}

function onBlur(): void {
  close();
  emit('blur');
}

function choose(option: ComboboxOption): void {
  emit('select', option.key);
  close();
}

function moveActive(step: 1 | -1): void {
  isOpen.value = true;
  const count = props.options.length;
  if (count === 0) return;
  const from = activeIndex.value < 0 && step < 0 ? 0 : activeIndex.value;
  activeIndex.value = (from + step + count) % count;
  document.getElementById(optionId(activeIndex.value))?.scrollIntoView?.({ block: 'nearest' });
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault();
    moveActive(event.key === 'ArrowDown' ? 1 : -1);
  } else if (event.key === 'Enter' && isOpen.value) {
    event.preventDefault();
    // 還沒移到任何一項時，只有唯一符合的才代選。
    const onlyMatch = props.options.length === 1 ? props.options[0] : undefined;
    const target = props.options[activeIndex.value] ?? onlyMatch;
    if (target) choose(target);
  } else if (event.key === 'Escape' && isOpen.value) {
    event.preventDefault();
    close();
  }
}
</script>

<template>
  <div class="combobox">
    <input
      :id="props.id"
      type="text"
      role="combobox"
      autocomplete="off"
      aria-autocomplete="list"
      :aria-expanded="isListShown ? 'true' : 'false'"
      :aria-controls="isListShown ? listboxId : undefined"
      :aria-activedescendant="isListShown && activeIndex >= 0 ? optionId(activeIndex) : undefined"
      :aria-invalid="props.invalid ? 'true' : undefined"
      :aria-describedby="props.describedBy"
      :value="query"
      :disabled="props.disabled"
      :placeholder="props.placeholder"
      @focus="isOpen = true"
      @blur="onBlur"
      @input="onInput"
      @keydown="onKeydown"
    />
    <ul
      v-if="isListShown"
      :id="listboxId"
      class="combobox__list"
      role="listbox"
      :aria-label="props.listLabel"
    >
      <li
        v-for="(option, index) in props.options"
        :id="optionId(index)"
        :key="option.key"
        role="option"
        class="combobox__option"
        :class="{ active: index === activeIndex, selected: option.key === props.selectedKey }"
        :aria-selected="option.key === props.selectedKey ? 'true' : 'false'"
        @mousedown.prevent="choose(option)"
      >
        {{ option.label }}
      </li>
      <li v-if="props.options.length === 0" class="tz-empty" role="presentation">
        {{ props.emptyText }}
      </li>
    </ul>
  </div>
</template>

<style scoped>
.combobox {
  position: relative;
}

.combobox__list {
  position: absolute;
  left: 0;
  right: 0;
  top: calc(100% + 4px);
  z-index: 15;
  max-height: 220px;
  overflow-y: auto;
  margin: 0;
  padding: 4px 0;
  list-style: none;
  background: var(--surface);
  border: 1px solid var(--control-border);
  border-radius: var(--radius-md);
  box-shadow: 0 8px 24px #34474724;
}

.combobox__option {
  padding: 8px 12px;
  font-size: 14px;
  font-weight: 400;
  color: var(--body);
  cursor: pointer;
}

.combobox__option:hover,
.combobox__option.active {
  background: var(--highlight-bg);
  color: var(--jade);
}

.combobox__option.selected {
  font-weight: 600;
  background: var(--jade);
  color: var(--jade-ink);
}

/* 已選的一項同時是鍵盤所在的一項時，仍要看得出鍵盤在哪裡。 */
.combobox__option.active {
  outline: 2px solid var(--jade);
  outline-offset: -2px;
}

.combobox__option.active.selected {
  outline-color: var(--jade-ink);
}

.tz-empty {
  padding: 8px 12px;
  font-size: 13.5px;
  font-weight: 400;
  color: var(--muted);
}
</style>
