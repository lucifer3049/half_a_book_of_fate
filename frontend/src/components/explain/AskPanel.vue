<script setup lang="ts">
/**
 * 「問 AI」分頁（003 tasks T027；FR-001、FR-006、FR-012、FR-020、FR-021、FR-027）：
 * 同意、對話或危機文案三者之一。
 *
 * 等待時輸入區收起，只留「取消」；沒有得到回答時，問題回到輸入框，同一個按鈕就能再送。
 * 送出後焦點移到這一題，回答接在它後面；原來的控制項消失而焦點遺失時，才再移動一次。
 */
import { computed, nextTick, useTemplateRef, watch } from 'vue';
import {
  HELP_LINES,
  MOCK_NOTE,
  MOCK_TERMS_CODE,
  failureText,
  isRetryable,
  needsHelpLines,
  suggestedQuestions,
} from '../../labels/explain';
import { toOneLine, useExplainStore } from '../../stores/explain';
import AnswerCard from './AnswerCard.vue';
import ConsentPanel from './ConsentPanel.vue';
import CrisisNotice from './CrisisNotice.vue';

const MAX_LENGTH = 200;
/** 到這個字數才顯示計數。 */
const COUNTER_FROM = 180;
/** 輸入法選字時按下的 Enter；Safari 的 `isComposing` 這時已經是 false。 */
const IME_KEY_CODE = 229;

const explain = useExplainStore();

const root = useTemplateRef<HTMLElement>('root');

const isMock = computed(() => explain.terms?.retention_code === MOCK_TERMS_CODE);
const entries = computed(() => [
  ...explain.turns,
  ...(explain.pending === null ? [] : [{ question: explain.pending, answer: null }]),
]);
const chips = computed(() => suggestedQuestions(explain.turns.at(-1)?.answer.next_questions ?? []));

const length = computed(() => [...toOneLine(explain.draft)].length);
const excess = computed(() => length.value - MAX_LENGTH);

const error = computed(() => {
  const { failure } = explain;
  if (!failure) return null;
  return {
    ...failureText(failure, failure.at),
    needsHelp: needsHelpLines(failure),
    canRetry: isRetryable(failure, failure.at) && toOneLine(explain.draft) === failure.question,
  };
});

async function focusOn(selector: string): Promise<void> {
  await nextTick();
  root.value?.querySelector<HTMLElement>(selector)?.focus();
}

const focusPrompt = () => focusOn('.ask__prompt');
const focusLastTurn = () => focusOn('.ask__turn:last-child');
const focusInput = () => focusOn('#ask-text');

function send(question: string): void {
  void explain.ask(question);
  if (explain.pending !== null) void focusLastTurn();
}

function onEnter(event: KeyboardEvent): void {
  if (event.isComposing || event.keyCode === IME_KEY_CODE) return;
  event.preventDefault();
  send(explain.draft);
}

function agree(): void {
  explain.agree();
  void focusPrompt();
}

function resume(): void {
  explain.resume();
  void focusPrompt();
}

function clear(): void {
  explain.clear();
  void focusPrompt();
}

function cancel(): void {
  explain.cancel();
  void focusInput();
}

watch(
  () => explain.pending,
  async (pending) => {
    if (pending !== null) return;
    await nextTick();
    if (document.activeElement !== document.body) return;
    await (explain.failure ? focusInput() : focusLastTurn());
  },
);
</script>

<template>
  <section ref="root" class="ask" aria-labelledby="ask-title">
    <h2 id="ask-title" class="sr-only">問 AI</h2>
    <p v-if="isMock && !explain.stopped" class="notice-box" data-testid="mock-note">
      {{ MOCK_NOTE }}
    </p>

    <CrisisNotice v-if="explain.stopped" @resume="resume" />
    <ConsentPanel
      v-else-if="!explain.isAgreed && explain.terms"
      :terms="explain.terms"
      :changed="explain.termsChanged"
      @agree="agree"
    />

    <template v-else>
      <p v-if="entries.length === 0" class="ask__prompt" tabindex="-1">
        想從哪裡開始？可以選一題，也可以自己打。
      </p>
      <ol v-else class="ask__log" aria-label="對話內容">
        <li v-for="(entry, index) in entries" :key="index" class="ask__turn" tabindex="-1">
          <p class="ask__question"><span class="sr-only">你問：</span>{{ entry.question }}</p>
          <AnswerCard v-if="entry.answer" :answer="entry.answer" />
          <div v-else class="ask__waiting">
            <p>正在看你的命盤，請稍等一下…</p>
            <button type="button" class="text-button" @click="cancel">取消</button>
          </div>
        </li>
      </ol>

      <div v-if="explain.pending === null" class="ask__composer">
        <div class="ask__chips" role="group" aria-label="建議的問題">
          <button v-for="question in chips" :key="question" type="button" @click="send(question)">
            {{ question }}
          </button>
        </div>

        <div v-if="error" class="ask__error" role="alert" data-testid="ask-error">
          <h3>{{ error.title }}</h3>
          <p>{{ error.text }}</p>
          <p v-if="error.needsHelp" data-testid="help-lines">{{ HELP_LINES }}</p>
        </div>

        <form @submit.prevent="send(explain.draft)">
          <label class="sr-only" for="ask-text">你的問題</label>
          <textarea
            id="ask-text"
            v-model="explain.draft"
            rows="2"
            placeholder="自己打一個問題"
            aria-describedby="ask-hint"
            autocomplete="off"
            @keydown.enter.exact="onEnter"
          />
          <button type="submit" class="action" :disabled="length === 0">
            {{ error?.canRetry ? '再試一次' : '送出' }}
          </button>
        </form>

        <div class="ask__foot">
          <p id="ask-hint">
            請不要寫姓名、電話等個人資料。
            <span v-if="length >= COUNTER_FROM" data-testid="counter">
              {{ length }}／{{ MAX_LENGTH
              }}<template v-if="excess > 0">，多了 {{ excess }} 字</template>
            </span>
          </p>
          <button v-if="entries.length > 0" type="button" class="text-button" @click="clear">
            清除對話
          </button>
        </div>
        <p v-if="explain.isHistoryCut" class="ask__limit" data-testid="history-note">
          AI 只會參考最近三題。
        </p>
      </div>
    </template>
  </section>
</template>

<style scoped>
.ask {
  width: 100%;
  max-width: 760px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.ask__prompt {
  text-align: center;
}

.ask__prompt:focus,
.ask__turn:focus {
  outline: none;
}

.ask__log {
  margin: 0;
  padding: 0;
  list-style: none;
}

.ask__log,
.ask__turn,
.ask__composer {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.ask__question {
  align-self: flex-end;
  max-width: 85%;
  padding: 10px 16px;
  border-radius: 16px 16px 4px;
  background: var(--jade);
  color: var(--jade-ink);
  line-height: 1.65;
  overflow-wrap: anywhere;
}

.ask__waiting {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 16px;
}

.ask__waiting p {
  animation: ask-wait 2.4s ease-in-out infinite;
}

@keyframes ask-wait {
  50% {
    opacity: 0.6;
  }
}

.ask .text-button {
  min-height: 44px;
  padding: 4px 16px;
}

.ask__error {
  padding: 14px 18px;
  border: 1px solid var(--notice-border);
  border-radius: 12px;
  background: var(--notice-bg);
  color: var(--notice-text);
}

.ask__error h3 {
  font-size: 17px;
}

.ask__error p {
  margin-top: 4px;
}

.ask__chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.ask__chips button {
  min-height: 44px;
  padding: 6px 16px;
  border: 1px solid var(--control-border);
  border-radius: 22px;
  background: var(--surface);
  color: var(--heading);
  font-size: 15px;
  text-align: left;
}

.ask__chips button:hover {
  background: var(--highlight-bg);
}

.ask form {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 10px;
}

.ask textarea {
  min-width: 0;
  padding: 10px 14px;
  border: 1px solid var(--control-border);
  border-radius: 10px;
  background: var(--surface);
  color: var(--body);
  font: 400 17px / 1.6 var(--sans);
  resize: vertical;
}

.ask textarea::placeholder {
  color: var(--muted);
}

.ask textarea:focus-visible {
  outline: var(--focus-ring);
  outline-offset: 2px;
}

.ask__foot {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 4px 16px;
}

.ask__foot,
.ask__limit {
  font-size: 14px;
  color: var(--muted);
}

@media (max-width: 560px) {
  .ask form {
    grid-template-columns: 1fr;
  }
}
</style>
