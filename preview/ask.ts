// 「問 AI」原型：回答全部是預寫的，不連任何 AI 服務。盤面事實取自 report.ts 的範例命盤。
// 正式版由後端呼叫 AI（先接 Claude，保留換成其他供應商的彈性），前端不接觸金鑰。
import { computed, defineComponent, nextTick, ref, type PropType } from 'vue'
import * as R from './report'
import template from './ask.html'

type Answer = { kind?: 'limit' | 'error' | 'crisis', title?: string, text: string[], basis?: string[], next?: string[] }
type Turn = { q: string, hidden?: boolean, a: Answer | null }

// 供應商資訊由後端設定提供，換供應商時頁面不用改。
const provider = { name: 'Anthropic（Claude）', keep: '對方通常保留資料 30 天，被判定違反使用規範的內容可能更久' }
const starters = ['這張盤的重點是什麼？', '今年可以留意什麼？', '現在這十年的主題是什麼？', '我適合什麼樣的工作方式？', '「七殺」是什麼意思？']

const crisis: Answer = {
  kind: 'crisis', title: '先照顧你自己',
  // 依元辰宮素材的定案文案，只把「不畫宮」改成命盤；正式版文案須由專案負責人核定。
  text: ['聽起來你現在真的很辛苦。先不談命盤了，你的狀態比一張命盤重要。', '如果你有傷害自己的念頭，請先找人陪你：台灣安心專線 1925（24 小時）、生命線 1995、張老師 1980；緊急狀況請打 110 或 119。', '你也可以先告訴一位信任的人，讓他陪你度過這一陣子。'],
}
const failed: Answer = { kind: 'error', title: 'AI 現在沒有回應', text: ['你的問題還在。命盤和報告不受影響，可以稍後再試。'] }

function answer(q: string, c: R.Chart): Answer {
  const hour = c.pillars[3]
  const now = R.steps[R.nowStep]
  const has = (...words: string[]) => words.some(w => q.includes(w))
  if (has('離婚', '分手', '結婚', '外遇', '復合')) return {
    kind: 'limit', title: '命盤不能告訴你會不會發生',
    text: ['會不會結婚或分開，要看兩個人怎麼相處，命盤沒辦法斷定，我也不會替你預測。', '可以談的是相處傾向：你的日支藏著偏印，傳統上比喻需要獨處、心裡想得多。覺得悶的時候，先說一句「我需要想一下」，對方比較不會誤會。'],
    basis: ['日支：戌，本氣是戊（偏印）'], next: ['我和人相處時要注意什麼？', '今年可以留意什麼？'],
  }
  if (has('股票', '投資', '基金', '買哪', '樂透', '虛擬幣')) return {
    kind: 'limit', title: '我不提供投資建議',
    text: ['命盤不能用來選股票或判斷何時買賣。錢的決定，請看你的收支和風險承受度，必要時找合格的專業人員。', '如果想了解的是自己花錢和冒險的習慣，可以換個方式問我。'],
    next: ['我做決定時有什麼習慣？', '我適合什麼樣的工作方式？'],
  }
  if (has('生病', '癌', '疾病', '健康', '壽命', '懷孕')) return {
    kind: 'limit', title: '健康問題請找醫師',
    text: ['命盤不能判斷身體狀況，也不能預測疾病。身體不舒服時，請直接看醫師。'], next: ['今年可以留意什麼？'],
  }
  if (has('重點', '整體', '特色')) return {
    text: ['代表你的是庚金，傳統上比作刀劍和礦石：個性直接、做事乾脆，重視義氣。',
      hour.gan === '己' ? '月柱露出七殺，像是推著你往前的壓力；年柱和時柱又有偏印、正印，代表思考和學習。放在一起看，你可能外表果斷，心裡其實會想很多遍。' : '月柱露出七殺，像是推著你往前的壓力；時柱露出比肩，代表靠自己。放在一起看，你可能習慣自己扛事情，不太主動求助。',
      '可以試著在決定之前，把想法講給一個信任的人聽，常常會比自己悶著想更快有結論。'],
    basis: ['日主：庚金', '月干：丙（七殺）', '年干：戊（偏印）', `時干：${hour.gan}（${hour.god}）`], next: ['「七殺」是什麼意思？', '我適合什麼樣的工作方式？'],
  }
  if (has('今年', '2026', '流年')) return {
    text: ['今年是丙午年。丙對庚金來說是七殺，傳統上比喻要求、挑戰和被推著走的感覺，所以今年的主題偏向「在壓力下做取捨」。', '這是傾向，不是一定會發生什麼事。可以先挑最重要的一兩件事做，也要刻意安排休息。'],
    basis: ['流年：丙午（天干七殺、地支本氣正官）', `大運：${now.gz}（${now.god}）`], next: ['現在這十年的主題是什麼？', '「七殺」是什麼意思？'],
  }
  if (has('十年', '大運')) return {
    text: [`你現在走的是${now.gz}大運，大約從 ${now.from} 年到 ${now.from + 10} 年。`, '天干庚和你的日主相同，叫做比肩，傳統上代表自主、同伴和競爭。這十年的主題可能是「照自己的方式做，同時學會和同輩合作」。', '合作時先把分工講清楚，會比事後協調省力。'],
    basis: [`大運：${now.gz}（天干${now.god}、地支本氣${now.inner}）`, '日主：庚金'], next: ['今年可以留意什麼？', '我適合什麼樣的工作方式？'],
  }
  if (has('工作', '職業', '事業')) return {
    text: ['命盤不能指定你該做哪一行，但可以看出做事的傾向。', '七殺露在月柱，你可能在目標明確、有一點挑戰的環境比較有精神；偏印也露出來，表示你同時需要能安靜研究的時間。', '找工作或分配任務時，可以問自己兩件事：目標清不清楚？有沒有一段不被打斷的時間？'],
    basis: ['月干：丙（七殺）', '年干：戊（偏印）'], next: ['我做決定時有什麼習慣？', '今年可以留意什麼？'],
  }
  if (has('七殺')) return {
    text: ['七殺是十神之一。你的日主是庚金，而丙火會剋金，兩者又同屬陽，這種關係就叫七殺。', '名字聽起來嚇人，其實只是古代的稱呼，不代表會出事。現在可以理解成「推著你成長的壓力」：能帶來魄力，也容易讓人太緊繃。'],
    basis: ['日主：庚金（陽）', '月干：丙火（陽）'], next: ['這張盤的重點是什麼？', '今年可以留意什麼？'],
  }
  if (has('決定', '習慣', '相處', '個性')) return {
    text: ['庚金傳統上比作礦石和刀劍，講話和決定都偏直接；偏印則讓你在開口前先想很多。', '別人看到的可能只有最後那個乾脆的結論，不知道你想過什麼。多說一句「我考慮過哪些事」，溝通會順很多。'],
    basis: ['日主：庚金', '年干：戊（偏印）'], next: ['我適合什麼樣的工作方式？', '這張盤的重點是什麼？'],
  }
  return { kind: 'limit', title: '原型沒有準備這題', text: ['正式版會由 AI 根據命盤回答。和命盤無關的問題，AI 會說明它只能回答命盤相關的內容。', '現在可以先試試下面的問題。'], next: starters.slice(0, 3) }
}

export const AskAi = defineComponent({
  template,
  props: { chart: { type: Object as PropType<R.Chart>, required: true } },
  setup(props) {
    const agreed = ref(false), log = ref<Turn[]>([]), text = ref(''), busy = ref(false), broken = ref(false), stopped = ref(false)
    const chips = computed(() => log.value.at(-1)?.a?.next ?? starters)
    const wait = () => new Promise(done => setTimeout(done, 900))
    const focus = (selector: string) => nextTick(() => document.querySelector<HTMLElement>(selector)?.focus({ preventScroll: true }))
    const show = () => nextTick(() => document.querySelector('.ask-log>:last-child')?.scrollIntoView({ block: 'nearest' }))
    function agree() { agreed.value = true; focus('#ask-text') }
    async function reply(turn: Turn) {
      busy.value = true; turn.a = null; show()
      const chart = props.chart
      await wait()
      busy.value = false
      if (!log.value.includes(turn)) return
      turn.a = broken.value ? failed : answer(turn.q, chart)
      show()
    }
    function send(raw: string) {
      const q = raw.trim()
      if (!q || busy.value) return
      text.value = ''
      // 危機訊號在送出之前攔下：不保留原文。正式版由後端判斷。
      if (/想死|自殺|自殘|不想活|活不下去|傷害自己|結束生命/.test(q)) {
        log.value.push({ q: '', hidden: true, a: crisis }); stopped.value = true; show(); return
      }
      log.value.push({ q, a: null }); void reply(log.value.at(-1)!)
    }
    function enter(e: KeyboardEvent) { if (!e.isComposing) { e.preventDefault(); send(text.value) } }
    function resume() { stopped.value = false; focus('#ask-text') }
    function clear() { log.value = []; stopped.value = false; focus('#ask-text') }
    function reset() { log.value = []; stopped.value = false; agreed.value = false; broken.value = false; text.value = ''; focus('#ask-title') }
    return { provider, agreed, log, text, busy, broken, stopped, chips, agree, send, enter, retry: (i: number) => reply(log.value[i]), resume, clear, reset }
  },
})
