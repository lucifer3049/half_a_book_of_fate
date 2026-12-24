<script setup lang="ts">
/**
 * 出生地選單（tasks T207、T217；FR-056；US9 #2、#5；contracts/ui-simplified-page.md §2）。
 * 選了地點就由表單帶入時區與代表經度；地名只留在這個欄位，不送往後端。
 */
import { computed, ref } from 'vue';
import { findPlace, searchPlaces, type Place } from '../../data/places';
import { timezoneLabel } from '../../labels';
import SearchCombobox from './SearchCombobox.vue';

const props = defineProps<{
  /** 表單目前採用的時區（IANA）與經度；可能已在專業設定改過。 */
  timezone: string;
  longitude: number | null;
  error?: string | undefined;
  disabled?: boolean;
}>();

const emit = defineEmits<{
  /** 使用者選定（可能是同一個地點）或取消選定；null 表示輸入的文字不再是清單中的地點。 */
  change: [place: Place | null, previous: Place | null];
  /** 離開欄位時，代為選回上一次選定的同一個地點；使用者改過的時區與經度要保留。 */
  restore: [place: Place];
  'open-settings': [];
}>();

const query = defineModel<string>('query', { required: true });
const selected = ref<Place | null>(null);
/** 上一次選定的地點；輸入的文字暫時不符合時仍記得，空著離開欄位才忘記。 */
let lastSelected: Place | null = null;

const matches = computed(() => searchPlaces(query.value));
const options = computed(() => matches.value.map(({ id, name }) => ({ key: id, label: name })));

const isRepresentative = computed(
  () =>
    selected.value !== null &&
    props.timezone === selected.value.timezone &&
    props.longitude === selected.value.longitude,
);

const longitudeText = computed(() => {
  if (props.longitude === null) return '未填';
  return `${Math.abs(props.longitude)}°${props.longitude < 0 ? 'W' : 'E'}`;
});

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
  if (place?.id !== selected.value?.id) setSelected(place);
}

function onSelect(id: string): void {
  const place = matches.value.find((item) => item.id === id);
  if (!place) return;
  query.value = place.name;
  setSelected(place);
}

/** 離開欄位時，打的字只符合一個地點就採用它；符合多個時不代選。換了地點就等同明確選擇。 */
function onBlur(): void {
  if (query.value.trim() === '') {
    lastSelected = null;
    return;
  }
  const [only, ...others] = matches.value;
  if (!only || others.length > 0) return;
  query.value = only.name;
  if (only.id === selected.value?.id) return;
  if (only.id !== lastSelected?.id) {
    setSelected(only);
    return;
  }
  selected.value = only;
  emit('restore', only);
}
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
        placeholder="選擇縣市，例如 台中市"
        :options="options"
        :selected-key="selected?.id"
        :invalid="Boolean(props.error)"
        :described-by="describedBy"
        :disabled="props.disabled"
        @update:model-value="onQuery"
        @select="onSelect"
        @blur="onBlur"
      />
      <small v-if="selected" id="birth-place-summary" data-testid="place-summary">
        時區：{{ props.timezone === '' ? '未選' : timezoneLabel(props.timezone) }}｜經度：{{
          longitudeText
        }}{{ isRepresentative ? '（縣市代表值）' : '' }}
      </small>
      <div
        v-if="matches.length === 0"
        id="birth-place-no-match"
        class="place-no-match"
        data-testid="place-no-match"
      >
        <small>清單目前只有台灣縣市。其他地點請在專業設定選時區並填經度。</small>
        <button type="button" class="text-button" @click="emit('open-settings')">
          打開專業設定
        </button>
      </div>
      <p v-if="props.error" id="birth-place-error" class="field-error" role="alert">
        {{ props.error }}
      </p>
    </div>
  </fieldset>
</template>

<style scoped>
.place-no-match {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
}
</style>
