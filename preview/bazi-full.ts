// 內容補充版八字命盤（#/bazi-full）。版面取自正式頁 frontend/src/components/bazi，另加七項新內容。
// 資料固定：合成案例 1988-04-25 06:00 臺中，男。既有值取自正式頁後端的回應，新值離線算好，
// 算法與手算過程見 specs/002-bazi-chart/research-content.md。這裡只排版，不排盤。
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
// 旺相休囚死：辰月以土為旺（素材 §2.3、§12.1）
const seasonal: Record<string, [state: string, why: string]> = {
  木:['囚','木剋土，剋當令者為囚'], 火:['休','火生土，生當令者為休'], 土:['旺','辰月由土當令'],
  金:['相','土生金，當令者所生為相'], 水:['死','土剋水，當令者所剋為死'],
}
// 人元司令：徐樂吾表辰月（素材 §14.2）
const command = [
  { stem:'乙木', e:0, days:9, range:'4/4 21:39 起' },
  { stem:'癸水', e:4, days:3, range:'4/13 21:39 起' },
  { stem:'戊土', e:2, days:18, range:'4/16 21:39 起' },
]
const commandDay = 20.35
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
    return {...data, NOW, shensha, seasonal, command, commandDay, auxiliary, stepIndex, step, rows, yearShown, showLuck, showMore,
      luckColumns, choose, page, allOpen, toggleAll, submit, submitted}
  }
})
