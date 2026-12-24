<script setup lang="ts">
/**
 * 出生地選單（tasks T207、T217、T240；FR-056；US9 #2、#5；contracts/ui-easy-input.md §5）：台灣縣市與
 * 國外城市同一個清單。選了地點就由表單帶入時區與代表經度；地名只留在這個欄位，不送往後端。
 */
import { computed, ref } from 'vue';
import { findPlace, recognizeBirthPlace, searchBirthPlaces, type Place } from '../../data/places';
import type { TimezoneOption } from '../../labels';
import SearchCombobox from './SearchCombobox.vue';
import { useAfterPress } from './useAfterPress';

const props = defineProps<{
  cities: readonly TimezoneOption[];
  error?: string | undefined;
  disabled?: boolean;
}>();

const emit = defineEmits<{
  /** 使用者選定（可能是同一個地點）或取消選定；null 表示輸入的文字不再是清單中的地點。 */
  change: [place: Place | null, previous: Place | null];
  /** 由輸入的文字選回上一次選定的同一個地點；使用者改過的經度要保留。 */
  restore: [place: Place];
  /** 離開欄位時有好幾個地點符合，要由使用者從清單選。 */
  ambiguous: [];
}>();

const query = defineModel<string>('query', { required: true });
const afterPress = useAfterPress();
const selected = ref<Place | null>(null);
/** 上一次選定的地點；輸入的文字暫時不符合時仍記得，空著離開欄位才忘記。 */
let lastSelected: Place | null = null;

const matches = computed(() => searchBirthPlaces(query.value, props.cities));
const options = computed(() => matches.value.map(({ id, name }) => ({ key: id, label: name })));

const describedBy = computed(
  () =>
    [
      props.error ? 'birth-place-error' : '',
      selected.value ? 'birth-place-summary' : '',
      matches.value.length === 0 ? 'birth-place-no-match' : '',
    ]
      .filter(Boolean)
      .join(' ') || undefined,
);

function setSelected(place: Place | null): void {
  const previous = selected.value;
  selected.value = place;
  if (place) lastSelected = place;
  emit('change', place, previous);
}

function onQuery(text: string): void {
  query.value = text;
  const place = findPlace(text) ?? null;
  if (place) adoptTyped(place);
  else if (selected.value) setSelected(null);
}

/** 採用由文字認出的地點：換了地點就等同明確選擇，同一個地點則保留使用者改過的經度。 */
function adoptTyped(place: Place): void {
  if (place.id === selected.value?.id) return;
  if (place.id !== lastSelected?.id) {
    setSelected(place);
    return;
  }
  selected.value = place;
  emit('restore', place);
}

function onSelect(id: string): void {
  const place = matches.value.find((item) => item.id === id);
  if (!place) return;
  query.value = place.name;
  setSelected(place);
}

/** 離開欄位或送出時，認得出打的是哪個地點就採用它。 */
function settle(): void {
  if (query.value.trim() === '') {
    lastSelected = null;
    return;
  }
  const place = recognizeBirthPlace(query.value, props.cities);
  if (!place) return;
  query.value = place.name;
  adoptTyped(place);
}

function onLeave(): void {
  settle();
  if (query.value.trim() !== '' && !selected.value && matches.value.length > 1) emit('ambiguous');
}

/** 按 Enter 送出時還沒離開欄位，由表單先呼叫 `settle`。 */
defineExpose({ settle });
</script>

<template>
  <fieldset class="field-group" data-field-group="place">
    <legend>出生地</legend>
    <div class="field" data-field="place">
      <label class="sr-only" for="birth-place">出生地</label>
      <SearchCombobox
        id="birth-place"
        :model-value="query"
        list-label="出生地清單"
        placeholder="打縣市或城市，例如 台中、東京"
        :options="options"
        :selected-key="selected?.id"
        :invalid="Boolean(props.error)"
        :described-by="describedBy"
        :disabled="props.disabled"
        @update:model-value="onQuery"
        @select="onSelect"
        @blur="afterPress(onLeave)"
      />
      <small v-if="selected" id="birth-place-summary" class="summary" data-testid="place-summary">
        <span aria-hidden="true">✓ </span>{{ selected.name }}｜時差已自動處理
      </small>
      <small v-if="matches.length === 0" id="birth-place-no-match" data-testid="place-no-match">
        清單沒有這個地方。請改選同一個國家、時區相同的城市，例如大阪可選東京。
      </small>
      <p v-if="props.error" id="birth-place-error" class="field-error" role="alert">
        {{ props.error }}
      </p>
    </div>
  </fieldset>
</template>

<style scoped>
.field .summary {
  font-size: 14px;
  font-weight: 600;
  color: var(--jade);
}
</style>
