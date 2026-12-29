// 各家說法頁籤（#/bazi-books，2026-12-27 原型）。共用的命盤只放一份，各書說法不同的地方才分頁籤。
// 盤面取自後端對素材 §18 示範命盤（1990-05-15 10:30 臺北時區，男，虛構案例）的回應，這裡只排版，不排盤。
// 原文讀自：窮通寶鑑、滴天髓闡微、三命通會（四庫全書本）卷三為維基文庫；子平真詮評註為 backend/.cache/reference-raw 的三份電子版。
// 都沒有和紙本核對；簡體字與異體字已改成通行的繁體字。
import { defineComponent, ref, computed, nextTick } from 'vue'
import template from './bazi-books.html'

type Hidden = [stem: string, element: number, god: string]
interface Pillar { id: string; pos: string; g: string; ge: number; z: string; ze: number; god: string; hid: Hidden[] }
interface Quote { text: string; by: string; plain: string }
/** `clear`：書上說不要有，盤裡也沒有。 */
type State = 'in' | 'has' | 'none' | 'clear'
interface Need { what: string; role: string; state: State; where: string }

const pillars: Pillar[] = [
  { id:'y', pos:'年柱', g:'庚', ge:3, z:'午', ze:1, god:'比肩', hid:[['丁',1,'正官'],['己',2,'正印']] },
  { id:'m', pos:'月柱', g:'辛', ge:3, z:'巳', ze:1, god:'劫財', hid:[['丙',1,'七殺'],['庚',3,'比肩'],['戊',2,'偏印']] },
  { id:'d', pos:'日柱', g:'庚', ge:3, z:'辰', ze:2, god:'日主', hid:[['戊',2,'偏印'],['乙',0,'正財'],['癸',4,'傷官']] },
  { id:'h', pos:'時柱', g:'辛', ge:3, z:'巳', ze:1, god:'劫財', hid:[['丙',1,'七殺'],['庚',3,'比肩'],['戊',2,'偏印']] },
]
const steps = [['壬午',1997],['癸未',2007],['甲申',2017],['乙酉',2027],['丙戌',2037],['丁亥',2047],['戊子',2057],['己丑',2067]] as const
const STATE_NAMES: Record<State, string> = { in:'藏在地支', has:'有', none:'沒有', clear:'沒有' }

/** 頁籤。`marks` 是左邊命盤要圈出的字：柱別加 g（天干）、z（地支）或 h＋藏干。 */
const tabs = [
  { id:'all', slip:'各家對照', hint:'比一比', marks:[] as string[], legend:'' },
  { id:'qt', slip:'窮通寶鑑', hint:'看冷熱', marks:['dg','mz','mh戊','mh丙','dh戊','hh戊','hh丙'], legend:'圈起來的是日主、出生月份，還有這本書要的戊土和丙火。' },
  { id:'zp', slip:'子平真詮', hint:'看格局', marks:['mz','mh丙','yh己','mh戊','dh戊','hh戊','dh乙'], legend:'圈起來的是月支裡的七殺（丙）、印星（戊、己）和財星（乙）。' },
  { id:'dt', slip:'滴天髓', hint:'看支撐', marks:['yg','mg','hg','mh庚','hh庚','yh丁','dz'], legend:'圈起來的是天干的幫手、庚金的根、丁火和濕土辰。' },
  { id:'sm', slip:'三命通會', hint:'看神煞', marks:['yg','mg','dg','hg','mz','dz','hz'], legend:'圈起來的是查到神煞的天干和地支。' },
]

const lines = [
  { id:'qt', name:'窮通寶鑑', says:'初夏的庚金，最先要壬水。這張盤沒有壬。' },
  { id:'zp', name:'子平真詮', says:'七殺格。七殺要先管得住，才會變成助力。' },
  { id:'dt', name:'滴天髓', says:'月份不幫庚金，但根和幫手都有，不能只看月份就說它弱。' },
  { id:'sm', name:'三命通會', says:'查到天德、月德，也查到劫煞、亡神、寡宿。' },
]

const matrix = [
  { topic:'水', same:true, tag:'都想要水', chart:'四柱沒有壬水。', cells:[
    { say:'最先要用壬水', quote:'但先壬水，方得中和' },
    { say:'壬水是食神，能管住七殺；但日主要夠強才用得動', quote:'煞用食制者，上也' },
    { say:'壬水讓庚金變得清亮', quote:'得水而清' },
  ] },
  { topic:'火', same:false, tag:'說法不同', chart:'丙火藏在月支、時支，丁火藏在年支。', cells:[
    { say:'不怕丙火，還可以拿來輔助', quote:'丙不鎔金，故不畏火炎' },
    { say:'丙火是七殺，會攻擊日主，要先管住', quote:'煞以攻身，似非美物' },
    { say:'要的是丁火，丁火才煉得好庚金', quote:'得火而銳' },
  ] },
  { topic:'土', same:false, tag:'說法不同', chart:'日支辰是濕土，其他的土藏在年、月、時支。', cells:[
    { say:'排在壬水後面，第二個要用', quote:'次取戊土' },
    { say:'靠食神管七殺時怕土；日主弱的時候，反而要靠土', quote:'忌財印以資扶' },
    { say:'看乾濕：辰、丑的濕土養金，未、戌的燥土讓金變脆', quote:'土潤則生，土乾則脆' },
  ] },
]
const agreed = [
  ['出生時當令的是庚金', '《三命通會》和《子平真詮評註》附的日數表不同，但這張盤兩張表都算到庚。'],
  ['巳是庚金的長生', '《窮通寶鑑》《子平真詮》《滴天髓闡微》都這樣看，後兩本還說長生是比較重的根。'],
]

const qiongtong = {
  needs: [
    { what:'壬水', role:'最先要用', state:'none', where:'四柱沒有。目前大運甲申的申裡藏有壬，到 2027 年 8 月為止。' },
    { what:'戊土', role:'其次', state:'in', where:'月支巳、日支辰、時支巳' },
    { what:'丙火', role:'輔助', state:'in', where:'月支巳、時支巳' },
  ] as Need[],
  quotes: [
    { text:'四月庚金，長生於巳，巳內有戊。丙不鎔金，故不畏火炎，丙亦可作用，但先壬水，方得中和。', by:'原文', plain:'巳月是庚金的長生，巳裡也有戊土。丙火熔不了金，所以不怕夏天的火，丙火也用得上；但要先有壬水，才調和得過來。' },
    { text:'次取戊土，丙火佐之。三者皆全，登科及第，即透一二，亦非白丁。', by:'原文', plain:'接著用戊土，再用丙火輔助。三樣都有最好，有一兩樣露在天干也不錯。「登科及第」是古代考上科舉的說法。這張盤的戊、丙都藏在地支，沒有露在天干。' },
    { text:'須用壬丙戊，但非拘執先後，宜分病用藥。', by:'原文', plain:'先後順序不是死的，要看這張盤缺什麼，再補什麼。' },
  ] as Quote[],
}

const ziping = {
  paths: [
    { name:'用食神管住七殺', state:'none' as State, need:'食神是壬水。四柱沒有。', cond:'日主要夠強',
      quote:{ text:'七煞之格局亦不一：煞用食制者，上也。', by:'原文，沈孝瞻', plain:'七殺格有好幾種，用食神管住七殺，是最好的一種。' },
      note:{ text:'食神制煞，以身強為條件。', by:'後人註，徐樂吾', plain:'' } },
    { name:'用印星化解七殺', state:'in' as State, need:'印星是戊土、己土。四個地支都藏有，但沒有露在天干。', cond:'日主偏弱時改走這條',
      quote:{ text:'有七煞用印者，印能護煞，本非所宜，而印有情，便為貴格。', by:'原文，沈孝瞻', plain:'也有用印星的。印星會護著七殺，本來不適合；但配合得好，一樣是好的格局。' },
      note:{ text:'身弱則克泄交加，身不能當，惟有轉而就印。', by:'後人註，徐樂吾', plain:'' } },
  ],
  bad: { text:'七煞逢財無制，七煞格敗也。', by:'原文，沈孝瞻', plain:'七殺有財星助長，又沒有東西管住它，這個格局就壞了。這張盤沒有食神，財星乙木藏在日支辰，所以這一句要留意。' },
}

const ditian = {
  facts: [
    { name:'出生月份', value:'不幫庚金', where:'巳月火旺，金在最弱的「死」位。', good:false },
    { name:'根', value:'兩個', where:'月支巳、時支巳都藏有庚，也是庚的長生。', good:true },
    { name:'天干的幫手', value:'三個', where:'年干庚、月干辛、時干辛。', good:true },
    { name:'地支裡的印星', value:'四處', where:'年支己，月支、日支、時支戊。', good:true },
  ],
  likes: [
    { what:'壬水', role:'得水而清', state:'none', where:'四柱沒有' },
    { what:'丁火', role:'得火而銳', state:'in', where:'年支午' },
    { what:'濕土（辰、丑）', role:'土潤則生', state:'has', where:'日支就是辰' },
    { what:'燥土（未、戌）', role:'土乾則脆', state:'clear', where:'不會讓金變脆' },
  ] as Need[],
  verse: { text:'庚金帶煞，剛健為最。得水而清，得火而銳。土潤則生，土乾則脆。能贏甲兄，輸於乙妹。', by:'原文', plain:'庚金剛強。有水就清亮，有火就銳利；濕土養它，燥土讓它變脆。它勝得過甲木，遇到乙木卻會被牽住。' },
  note: { text:'得時俱為旺論，失令便作衰看，雖是至理，亦死法也。', by:'後人註，任鐵樵', plain:'當令就說旺、不當令就說衰，道理沒錯，但這樣看太死板。' },
}

const sanming = {
  stars: [
    { name:'天德貴人', where:'月干辛、時干辛', rule:'巳月看天干辛' },
    { name:'月德貴人', where:'年干庚、日干庚', rule:'巳酉丑月看天干庚' },
    { name:'劫煞', where:'月支巳、時支巳', rule:'日支是申子辰，看巳' },
    { name:'亡神', where:'月支巳、時支巳', rule:'年支是寅午戌，看巳' },
    { name:'寡宿', where:'日支辰', rule:'年支是巳午未，看辰' },
  ],
  virtue: { text:'夫德者，利物濟人，掩凶作善之謂也。', by:'原文，卷三〈論天月德〉', plain:'天德、月德的「德」，是幫助人、把壞事蓋過去的意思。同一篇說，命裡有凶煞時，這兩個可以化解，但要在日柱見到、又沒有被沖剋才好。這張盤的月德就在日干。' },
  disputes: [
    { name:'十惡大敗', where:'日柱庚辰', a:{ who:'書中一般說法', yes:true, text:'庚辰是十個日子之一，算。但「犯者未必皆凶」。' },
      b:{ who:'同書引《元白經》', yes:false, text:'要甲戌年生、又是庚辰日才算。這張盤是庚午年，不算。' } },
    { name:'學堂', where:'月支巳、時支巳', a:{ who:'本站目前查法', yes:true, text:'看日干。庚的長生在巳，所以查到。' },
      b:{ who:'《三命通會》', yes:false, text:'看納音。年柱庚午的納音屬土，長生不在巳，所以查不到。' } },
  ],
  others: '國印貴人、天醫、魁罡、流霞、弔客、福星貴人、德秀貴人',
}

export const BaziBooks = defineComponent({
  template,
  setup(){
    const active = ref('all')
    const tab = computed(()=>tabs.find(t=>t.id===active.value)!)
    const isMarked = (key:string)=>tab.value.marks.includes(key)
    async function open(id:string, focus = true){
      active.value = id
      await nextTick()
      if(focus) document.getElementById('bk-tab-'+id)?.focus({preventScroll:true})
      document.querySelector('.bk-tabs')?.scrollIntoView({block:'nearest'})
    }
    /** 左右鍵換頁籤，Home、End 到頭尾。 */
    function onKey(e:KeyboardEvent){
      const i = tabs.findIndex(t=>t.id===active.value), last = tabs.length-1
      const next = ({ ArrowRight:i===last?0:i+1, ArrowLeft:i===0?last:i-1, Home:0, End:last } as Record<string, number>)[e.key]
      if(next===undefined) return
      e.preventDefault()
      open(tabs[next]!.id)
    }
    return { pillars, steps, tabs, lines, matrix, agreed, qiongtong, ziping, ditian, sanming, STATE_NAMES, active, tab, isMarked, open, onKey }
  }
})
