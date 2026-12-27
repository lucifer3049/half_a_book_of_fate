<script setup lang="ts">
/**
 * 送出前的同意（003 tasks T027、T060；FR-006、FR-007、FR-008、FR-033）。
 * 供應商、模型、保留期間與訓練說明都取自條款；有不認得的代碼時不能同意。
 */
import { computed, onMounted, useTemplateRef } from 'vue';
import type { ExplainTerms } from '../../api/explain';
import { DISCLAIMER, dataUseText, HELP_LINES } from '../../labels/explain';

const props = defineProps<{ terms: ExplainTerms; changed: boolean }>();
defineEmits<{ agree: [] }>();

const heading = useTemplateRef<HTMLElement>('heading');
const dataUse = computed(() => dataUseText(props.terms));

// 條款改變時是頁面自己換成這個畫面，原來的焦點已經不在了。
onMounted(() => {
  if (props.changed) heading.value?.focus();
});
</script>

<template>
  <div class="panel consent" data-testid="consent">
    <h3 ref="heading" tabindex="-1">
      {{ changed ? '條款更新了，請再看一次' : '看不懂的地方，直接問' }}
    </h3>
    <!-- 問題被退回，沒有得到 AI 的回答（FR-012b）。 -->
    <p v-if="changed">{{ HELP_LINES }}</p>
    <p>AI 會看著這張命盤，用白話回答你。先看一下會送出什麼：</p>
    <div class="consent__data">
      <section aria-labelledby="consent-sent">
        <h4 id="consent-sent">會送給 AI</h4>
        <ul>
          <li>你打的字，原樣送出</li>
          <li>命盤結果，例如日主、十神、大運</li>
          <li>今年與明年的流年</li>
          <li>命盤與未來十年的解讀依據，包括家庭與健康的傾向</li>
          <li>追問時，也會送出前面最多三組問答</li>
        </ul>
      </section>
      <section aria-labelledby="consent-kept">
        <h4 id="consent-kept">不會直接送出</h4>
        <ul>
          <li>出生日期、時間與地點</li>
          <li>性別</li>
        </ul>
      </section>
    </div>
    <ul class="consent__notes">
      <li>懂命理的人可以從四柱反推大概的出生日期和時辰，也能從四柱與大運推得性別。</li>
      <li>請不要寫姓名、電話、地址；系統不一定認得出來。</li>
      <li>
        AI 由 {{ terms.provider_name }} 提供：{{ terms.model }} 回答，{{ terms.review_model }}
        複查。複查的 AI 看不到你的問題。
      </li>
      <li v-if="dataUse">{{ dataUse }}</li>
      <li>本站不保存對話，關掉頁面就清空。</li>
    </ul>
    <p class="consent__disclaimer">{{ DISCLAIMER }}</p>
    <template v-if="dataUse">
      <button type="button" class="action" @click="$emit('agree')">同意並開始</button>
      <p class="consent__decline">不同意也沒關係，命盤照常可以看。</p>
    </template>
    <p v-else class="notice-box">條款說明還沒準備好，暫時不能提問。請重新整理頁面再試。</p>
  </div>
</template>

<style scoped>
.consent {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.consent h3 {
  font-size: 19px;
}

.consent h3:focus {
  outline: none;
}

.consent h4 {
  font-size: 16px;
}

.consent ul {
  margin: 0;
  padding-left: 20px;
}

.consent__data {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.consent__data section {
  padding: 12px 16px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--surface);
}

.consent__notes,
.consent__disclaimer,
.consent__decline {
  font-size: 14.5px;
  overflow-wrap: anywhere;
}

.consent__decline {
  text-align: center;
}

@media (max-width: 560px) {
  .consent__data {
    grid-template-columns: 1fr;
  }
}
</style>
