// 內容補充版八字命盤（#/bazi-full）。版面取自正式頁 frontend/src/components/bazi，另加第十八輪的新內容。
// 資料固定：合成案例 1988-04-25 卯時（上午 5–7 點）臺中，男。既有值取自正式頁後端的回應，新值離線算好，
// 算法與手算過程見 specs/002-bazi-chart/research.md R-32～R-37，畫面文字以 contracts/ui-content.md 為準。這裡只排版，不排盤。
import { defineComponent, ref, computed } from 'vue'
import template from './bazi-full.html'
import raw from './bazi-full.data.json'

type Hidden = [stem: string, element: number, god: string, weight?: number, qi?: string]
type Event = [type: string, who: string]
interface Year { y: number; gz: string; god: string; hid: Hidden[]; age: number; natal: Event[]; luck: { step: number; ev: Event[] }[] }
interface Step { step: number; gz: string; god: string; hid: Hidden[]; from: number; to: number; age: number[]; real: string[]; at: string; ev: Event[] }
interface Pillar { pos: string; g: string; z: string; ge: number; ze: number; gy: string; zy: string; god: string; hid: Hidden[]; stage: string; own: string; nayin: [string, number]; void: string; xun: string; hit: string[] }
const data = raw as unknown as {
  pillars: Pillar[]; steps: Step[]; years: Year[]
  xiaoyun: { age: number; y: number; gz: string; god: string }[]
  elements: { el: string; e: number; score: number; pct: number }[]
  gods: [string, number, number][]
  relations: [type: string, who: string, adjacent: boolean, transform: string][]
}

const NOW = 2026
const shensha: Record<string, string[]> = { 年柱:['國印貴人'], 月柱:['國印貴人','華蓋'], 日柱:['金輿','魁罡'], 時柱:['桃花（咸池）','天醫'] }
// 人元司令：徐樂吾表辰月（素材 §14.2）
const command = [
  { stem:'乙木', e:0, days:9, on:false }, { stem:'癸水', e:4, days:3, on:false }, { stem:'戊土', e:2, days:18, on:true },
]
// 出生時間選單與正式頁相同（contracts/ui-easy-input.md §3）
const hours = ['半夜 12–1 點（早子時）','凌晨 1–3 點（丑時）','凌晨 3–5 點（寅時）','上午 5–7 點（卯時）','上午 7–9 點（辰時）','上午 9–11 點（巳時）','中午 11–1 點（午時）',
  '下午 1–3 點（未時）','下午 3–5 點（申時）','下午 5–7 點（酉時）','晚上 7–9 點（戌時）','晚上 9–11 點（亥時）','晚上 11–12 點（晚子時）','不知道']
const HOUR_NOTES: Record<string, string> = { [hours[0]!]:'這是生日當天剛開始的時候。', [hours[12]!]:'這是生日當天快結束的時候。', [hours[13]!]:'時柱等內容會標示「無法判定」。' }
const auxiliary = [
  ['胎元', [['', '丁未', '天河水']], '推算的受胎月份。傳統用來象徵出生前的根基，不是實際的受孕日期。'],
  ['胎息', [['', '乙卯', '大溪水']], '和日柱相合的一組干支。傳統當作胎元的補充，後來較少使用。'],
  ['命宮', [['', '辛酉', '石榴木']], '由出生月份和時辰定位。傳統用來看主要性向和人生重心。'],
  ['身宮', [['今法', '辛酉', '石榴木'], ['古法', '乙卯', '大溪水']], '和命宮搭配來看。傳統用來看後天的作為。'],
] as const

export const BaziFull = defineComponent({
  template,
  setup(){
    const stepIndex = ref(4)      // 0 是童限
    const yearShown = ref(NOW)
    const showLuck = ref(true)
    const showMore = ref(false)
    const submitted = ref('')
    const hour = ref(hours[3])
    const hourNote = computed(()=>HOUR_NOTES[hour.value!])
    const shown = computed(()=>{ const y = yearOf(yearShown.value); return {...y, luckEvents:y.luck.find(l=>l.step===stepIndex.value)?.ev ?? []} })
    const yearChoices = computed(()=>{ const from = step.value?.from ?? 1988, to = step.value?.to ?? 1991; return Array.from({length:to-from+1},(_,i)=>from+i) })
    const step = computed(()=>data.steps.find(s=>s.step===stepIndex.value))
    const yearOf = (y:number)=>data.years.find(x=>x.y===y)!
    /** 一步大運列十個西元年；末年交運前的幾個月由註腳說明。 */
    const rows = computed(()=>{
      const from = step.value?.from ?? 1988, count = step.value ? 10 : 4
      return Array.from({length:count},(_,i)=>{
        const y = yearOf(from+i)
        const luck = y.luck.find(l=>l.step===stepIndex.value)?.ev ?? []
        return {...y, events:[...y.natal,...luck], small:step.value?undefined:data.xiaoyun[i]}
      })
    })
    const luckColumns = computed(()=>{
      if(!showLuck.value) return []
      const y = yearOf(yearShown.value)
      return [{ name:'大運', ...(step.value ?? {gz:'',god:'',hid:[] as Hidden[]}) }, { name:'流年', gz:y.gz, god:y.god, hid:y.hid }]
    })
    function choose(n:number){
      stepIndex.value = n
      const s = data.steps.find(x=>x.step===n)
      const from = s?.from ?? 1988, to = s ? s.from+9 : 1991
      yearShown.value = NOW>=from && NOW<=to ? NOW : from
    }
    const page = ref<HTMLElement>()
    const allOpen = ref(false)
    function toggleAll(){
      allOpen.value = !allOpen.value
      page.value?.querySelectorAll<HTMLDetailsElement>('details.fold').forEach(d=>{ d.open = allOpen.value })
      showMore.value = allOpen.value
    }
    function submit(){ submitted.value = '原型不會排盤，右側固定顯示這筆合成資料的命盤。' }
    return {...data, NOW, shensha, command, auxiliary, hours, hour, hourNote, shown, yearChoices, stepIndex, step, rows, yearShown, showLuck, showMore,
      luckColumns, choose, page, allOpen, toggleAll, submit, submitted}
  }
})
