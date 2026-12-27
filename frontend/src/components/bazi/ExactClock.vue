<script setup lang="ts">
/**
 * 選填的幾點幾分（tasks T330、T343；FR-056、FR-076；US9 #1、#8、#11、#12；contracts/ui-easy-input.md
 * §3）：出生時間組裡、選單下方預設收合的一行。開合由使用者決定，只有這一欄有錯誤時才由表單展開。
 * 收合時，填好的時刻寫在標題旁。
 */
import { nextTick, ref, useTemplateRef } from 'vue';

const props = defineProps<{
  error?: string | undefined;
  disabled?: boolean;
}>();

const emit = defineEmits<{
  /** 在欄位按鍵後，內容是空的或已填完整。 */
  settled: [];
}>();

const clockText = defineModel<string>({ required: true });

const field = useTemplateRef<HTMLInputElement>('field');
const isOpen = ref(false);

function onToggle(event: Event): void {
  isOpen.value = (event.target as HTMLDetailsElement).open;
}

/** 展開並把焦點移到欄位。 */
async function reveal(): Promise<void> {
  isOpen.value = true;
  await nextTick();
  field.value?.focus();
}

/** 只填了一部分；這時欄位的值與沒填一樣是空字串。 */
function isIncomplete(): boolean {
  return field.value?.validity.badInput ?? false;
}

/** 從沒填完改成全部清空時，值前後都是空字串，瀏覽器不發出 `input`，所以看按鍵。 */
function onKeyup(): void {
  if (!isIncomplete()) emit('settled');
}

/** 清掉畫面上沒填完的部分；綁定的值本來就是空字串，不會自己更新。 */
function clear(): void {
  if (field.value) field.value.value = '';
}

defineExpose({ reveal, isIncomplete, clear });
</script>

<template>
  <details class="exact-clock" data-testid="exact-clock" :open="isOpen" @toggle="onToggle">
    <summary>
      知道幾點幾分？（選填）
      <small v-if="!isOpen && clockText">已填 {{ clockText }}</small>
    </summary>
    <div class="field" data-field="clock">
      <label for="birth-time">幾點幾分</label>
      <input
        id="birth-time"
        ref="field"
        v-model="clockText"
        type="time"
        :disabled="props.disabled"
        :aria-invalid="props.error ? 'true' : undefined"
        :aria-describedby="props.error ? 'birth-time-why birth-time-error' : 'birth-time-why'"
        @keyup="onKeyup"
      />
      <small id="birth-time-why">
        大運開始的日期會更準；換成太陽時間也需要它。填好後按「排出八字」。
      </small>
      <p v-if="props.error" id="birth-time-error" class="field-error" role="alert">
        {{ props.error }}
      </p>
    </div>
  </details>
</template>

<style scoped>
/* 選填，所以比表單的其他收合標題淡；高度相同。 */
.exact-clock > summary {
  min-height: 32px;
  cursor: pointer;
  font-size: 14px;
  line-height: 32px;
  color: var(--muted);
}

.exact-clock > summary small {
  font-size: 13px;
  font-weight: 400;
  /* 不沿用標題的 32px 行高：字級不同時，整行會高出 1px。 */
  line-height: 1;
  color: var(--muted);
}

.exact-clock > .field {
  margin-top: 4px;
}
</style>
