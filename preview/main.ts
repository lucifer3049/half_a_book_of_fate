// Three independent homepage studies, switchable with ?variant=A, B or C.
import { createApp, defineComponent, ref, reactive, computed, nextTick, watch } from 'vue'
import { river } from './river'
import { createPinia, defineStore } from 'pinia'
import template from './page.html'
import medallion from './medallion.html'
import birthTemplate from './birth.html'
import baziTemplate from './bazi.html'
import reportTemplate from './report.html'
import * as R from './report'
import { AskAi } from './ask'
import ziweiTemplate from './ziwei.html'
import yuanchenTemplate from './yuanchen.html'
import * as E from './eastern'
import { BaziFull } from './bazi-full'
import { BaziBooks } from './bazi-books'

const paths = [
  {
    name:'八字命盤', hint:'從四柱五行看性格與節奏', topic:'我的個性', question:'我做事有什麼習慣？',
    intro:'把出生的年、月、日、時排成四柱，從五行的關係，換個角度觀察自己的做事方式。',
    need:'出生年月日、時間與地點。時辰不詳時，有些部分就無法判讀。',
    example:'「四柱」是什麼？', more:'年、月、日、時各用一組天干與地支表示。四組加起來共八個字，就是「八字」這個名稱的由來。'
  },
  {
    name:'紫微斗數', hint:'從星曜與十二宮看人生面向', topic:'我和他人', question:'我在人際關係中是什麼樣子？',
    intro:'以十二宮整理生活中的不同面向。你可以從感興趣的宮位開始，看星曜的傳統象徵。',
    need:'出生年月日、時間與地點。出生時辰會影響宮位，建議先確認。',
    example:'「宮位」怎麼看？', more:'可以把宮位想成生活的不同主題。命宮談自己，交友宮談與朋友或同伴的互動，官祿宮則與工作有關。'
  },
  {
    name:'元辰宮', hint:'用心中景象探索當下感受', topic:'此刻的心情', question:'我最近過得怎麼樣？',
    intro:'想像一座屬於你的庭院，留意自己看見的景物與感受，藉此梳理最近的生活。',
    need:'不用生日或出生時間。只要找個安靜的片刻，依自己的感受想像。',
    example:'試著想像一扇門', more:'你走到庭院前，門是什麼顏色？你想推開它，還是在門外站一會兒？這個想像練習沒有標準答案。'
  }
]
const looks = ['水墨長卷','星夜觀象','彩繪小誌']
const routes = ['bazi','ziwei','yuanchen'] as const
// bazi-old：2026-12-16 的八字原型，留作對照；bazi-full：2026-12-25 的內容補充版；bazi-books：2026-12-27 的各家說法頁籤
const extraRoutes = ['bazi-old','bazi-full','bazi-books'] as const
type Route = 'home' | typeof extraRoutes[number] | typeof routes[number]
const parseRoute = ():Route => {
  const r=location.hash.replace(/^#\/?/,'')
  return ([...extraRoutes,...routes] as readonly string[]).includes(r) ? r as Route : 'home'
}
const current = () => Math.max(0,['A','B','C'].indexOf(new URL(location.href).searchParams.get('variant') || 'A'))
const usePreview = defineStore('preview', {
  state:()=>({
    variant:current(), openRow:1, route:parseRoute(),
    birth:{calendar:'solar', date:'1991-02-10', time:'09:30', unknownTime:false, place:'臺北市', gender:'女', trueSolar:true},
    charted:false,
    ycg:{who:'self', keep:false, agree:false, answers:E.questions.map(q=>q[4] as number), tags:[] as string[], story:E.story},
  }),
  actions:{
    change(index:number){
      this.variant=(index+3)%3
      const url=new URL(location.href)
      url.searchParams.set('variant','ABC'[this.variant])
      try { history.replaceState(null,'',url) } catch { location.assign(url.href) }
      window.scrollTo(0,0)
    }
  }
})
const Icon = defineComponent({
  props:{name:String},
  template:`<svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
  <g v-if="name==='0'">
    <path d="M17 3h14l12 12v18L31 45H17L5 33V15Z"/>
    <path d="M19 8h10m-10 3h10M19 37h4m3 0h3m-10 3h4m3 0h3" v-for="i in 4" :transform="'rotate('+45*i+' 24 24)'"/>
    <circle cx="24" cy="24" r="10"/><path fill="currentColor" stroke="none" d="M24 14a5 5 0 0 1 0 10 5 5 0 0 0 0 10 10 10 0 0 0 0-20"/>
    <circle cx="24" cy="19" r="1" fill="currentColor"/><circle cx="24" cy="29" r="1" fill="var(--paper)" stroke="none"/>
  </g>
  <g v-else-if="name==='1'">
    <circle cx="24" cy="24" r="19"/><circle cx="24" cy="24" r="15" stroke-dasharray=".5 4.2"/>
    <path d="M24 1v7m0 32v7M1 24h7m32 0h7M24 10l2.5 11.5L38 24l-11.5 2.5L24 38l-2.5-11.5L10 24l11.5-2.5Z"/>
    <path d="m16 16 4 4m8 8 4 4m-16 0 4-4m8-8 4-4"/>
  </g>
  <g v-else-if="name==='2'">
    <path d="M24 2v5M7 14q7 2 17-8 10 10 17 8-4 5-17 5T7 14ZM14 19v5m20-5v5M3 24q9 2 15-5m12 0q6 7 15 5-5 6-21 6T3 24Z"/>
    <path d="M10 29v12m4-11v11m20-11v11m4-12v12M20 41v-5a4 4 0 0 1 8 0v5M6 41h36M3 45h42M21 14h6"/>
  </g>
  <g v-else-if="name==='book'" stroke-width="2.4">
    <path d="M24 13Q18 7 5 8v29q13-1 19 4 6-5 19-4V8q-13-1-19 5v28"/>
    <path class="page-turn" d="M24 13Q30 6 38 4v28Q32 32 24 40Z" fill="var(--paper)" stroke-width="1.65"/>
  </g>
  <path v-else-if="name==='star'" fill="currentColor" d="M24 2Q25 23 46 24 25 25 24 46 23 25 2 24 23 23 24 2Z"/>
  <path v-else-if="name==='close'" stroke-width="2.8" d="M10 10l28 28m-28 0 28-28"/>
  <path v-else-if="name==='play'" fill="currentColor" d="M14 8v32l25-16Z"/>
  <path v-else-if="name==='pause'" stroke-width="5.5" d="M16 11v26m16-26v26"/>
  <path v-else-if="name==='expand'" stroke-width="2.8" d="M6 18V6h12m12 0h12v12M6 30v12h12m12 0h12V30"/>
  <path v-else-if="name==='replay'" stroke-width="3.2" d="M7 9v12h12M8 19a17 17 0 1 1 1 13"/>
  <path v-else-if="name==='chev'" stroke-width="3.5" d="m17 10 14 14-14 14"/>
  <g v-else-if="name==='info'" stroke-width="3"><circle cx="24" cy="24" r="19"/><path d="M24 21v13M24 14v1"/></g>
  <g v-else-if="name==='lock'" stroke-width="3"><rect x="10" y="21" width="28" height="21" rx="3"/><path d="M16 21v-6a8 8 0 0 1 16 0v6"/></g>
  <path v-else-if="name==='heart'" stroke-width="3" d="M24 40S7 30 7 18a9 9 0 0 1 17-4 9 9 0 0 1 17 4c0 12-17 22-17 22Z"/>
  <path v-else-if="name==='plus'" stroke-width="2.3" d="M7 24h34M24 7v34"/>
  <path v-else stroke-width="2.2" d="M3 24h41L31 12m13 12L31 36"/>
  </svg>`
})
const Switcher = defineComponent({
  setup(){return {s:usePreview(),looks}},
  template:`<nav class="switch" aria-label="切換首頁風格">
    <button aria-label="上一款" @click="s.change(s.variant-1)"><icon name="chev" class="flip"/></button>
    <button v-for="(label,i) in looks" :key="i" :aria-pressed="s.variant===i" @click="s.change(i)">
      <i :class="'dot d'+i"></i>{{label}}
    </button>
    <button aria-label="下一款" @click="s.change(s.variant+1)"><icon name="chev"/></button>
  </nav>`
})
const ModHead = defineComponent({
  props:{index:Number,title:String,lead:String},
  template:`<div class="mod-head">
    <nav class="crumbs" aria-label="麵包屑"><a href="#/">首頁</a><span aria-hidden="true">／</span><span aria-current="page">{{title}}</span></nav>
    <div class="mod-title"><medallion :index="index"/><div><h1 tabindex="-1">{{title}}</h1><p>{{lead}}</p></div></div>
  </div>`
})
const BirthForm = defineComponent({
  props:{label:String},
  emits:['done'],
  template:birthTemplate,
  setup(_,{emit}){
    const s=usePreview()
    return {b:s.birth, async submit(){
      s.charted=true;emit('done')
      await nextTick()
      if(matchMedia('(max-width:980px)').matches)document.querySelector('.mod-main')?.scrollIntoView({behavior:'smooth',block:'start'})
    }}
  }
})
const BaziPage = defineComponent({
  template:baziTemplate,
  setup(){
    const s=usePreview()
    const charted=computed({get:()=>s.charted,set:v=>{s.charted=v}})
    return {charted,...E}
  }
})
const ReportPage = defineComponent({
  template:reportTemplate,
  setup(){
    const home=R.places.find(p=>p.name==='台中市')!
    const sample={calendar:'solar',y:'1988',m:'4',d:'25',time:'06:30',unsure:false,shichen:'',query:home.name,place:home as typeof home|null,gender:'男',dateText:'19880425',clock:'6:30',half:'am',leap:false}
    const options={solar:false as boolean|string,yearStart:'',lateZi:'',sha:'',lon:''}
    const blankExpert=()=>Object.fromEntries(R.expert.flatMap(g=>g.items.map(s=>[s.key,0])))
    const f=reactive({...sample,y:'',m:'',d:'',time:'',query:'',place:null as typeof home|null,gender:'',dateText:'',clock:'',half:'',...options,expert:blankExpert()})
    // 生日可以連著打，也可以用任何符號隔開；年份在 189 以下當成民國年。只整理格式，日期對不對由後端判斷。
    const date=computed(()=>{
      const t=f.dateText.trim(), run=t.match(/^(\d{2,4})(\d{2})(\d{2})$/), parts=run?run.slice(1):t.match(/\d+/g)??[]
      if(parts.length!==3)return null
      const [y,m,d]=parts.map(Number), roc=y<=189
      return y>0&&m>=1&&m<=12&&d>=1&&d<=31&&(roc||y>=1900&&y<=2100)?{y:roc?y+1911:y,m,d,roc:roc?y:0}:null
    })
    const dateRead=computed(()=>{
      const v=date.value, lunar=f.calendar==='lunar'?'農曆 ':''
      if(v)return {ok:true,text:`✓ ${lunar}${v.y} 年 ${v.m} 月 ${v.d} 日${v.roc?`（民國 ${v.roc} 年）`:''}`}
      return {ok:false,text:f.dateText.replace(/\D/g,'').length>=8?'這個日期讀不懂，請檢查年、月、日。':'年月日連著打就好，民國年也可以，例如 770425。'}
    })
    const clock=computed(()=>{
      const m=f.clock.trim().match(/^(\d{1,2})\D*(\d{2})\D*$/)
      return m&&+m[1]<=23&&+m[2]<=59?{h:+m[1],min:m[2],sure:+m[1]>12||m[1][0]==='0'}:null
    })
    watch(clock,v=>{if(v?.sure)f.half=v.h>=12?'pm':'am'})
    function fixClock(){const v=clock.value;if(v&&(v.h>12||v.h===0))f.clock=`${v.h%12||12}:${v.min}`}
    const hour24=computed(()=>clock.value&&f.half?clock.value.h%12+(f.half==='pm'?12:0):null)
    const timeRead=computed(()=>{
      const v=clock.value,h=hour24.value
      if(!v)return {ok:false,text:f.clock.replace(/\D/g,'').length>=3?'這個時間讀不懂，請檢查幾點幾分。':'直接打數字，630 就是 6:30；也可以打 1830。'}
      if(h===null)return {ok:false,text:`${v.h}:${v.min}，請選上午或下午。`}
      const word=h===0?'半夜':h<12?'上午':h===12?'中午':h<18?'下午':'晚上'
      return {ok:true,text:`✓ ${word} ${h%12||12}:${v.min}`}
    })
    watch(date,v=>{f.y=v?String(v.y):'';f.m=v?String(v.m):'';f.d=v?String(v.d):''})
    watch([clock,hour24],()=>{f.time=clock.value&&hour24.value!==null?String(hour24.value).padStart(2,'0')+':'+clock.value.min:''})
    // 夏令時間會讓手錶的 00:30 變成前一天 23:30，所以只有 03:00～21:59、寅時到戌時才確定無關。
    const lateZi=computed(()=>f.unsure?!/^[寅卯辰巳午未申酉戌]/.test(f.shichen):!f.time||hour24.value!<3||hour24.value!>21)
    // 確定沒有影響的題目，直接說明原因，不再請使用者選。
    function noEffect(key:string){
      if(key==='lateZi'&&!f.solar&&!lateZi.value)return '你不是這個時段出生，這題不用選。'
      if(key==='yearStart'&&f.calendar==='solar'&&+f.m>=3)return `你是 ${f.m} 月出生，這題不用選。`
      return ''
    }
    const showExpert=(s:{needs?:string})=>!s.needs||(s.needs==='sha'?f.sha!=='':!!f.solar||lateZi.value)
    const changed=computed(()=>[...Object.entries(options).filter(([k,v])=>(f as any)[k]!==v),...R.expert.flatMap(g=>g.items).filter(s=>f.expert[s.key]!==0&&showExpert(s))])
    function resetAll(){Object.assign(f,options,{expert:blankExpert()})}
    const fill=()=>{Object.assign(f,sample);error.value=''}
    const done=ref(false), error=ref(''), open=ref(false), active=ref(0), step=ref(R.nowStep), typed=ref(false)
    const clean=(t:string)=>t.trim().replace(/臺/g,'台')
    const hits=computed(()=>{
      const q=typed.value?clean(f.query):''
      return R.places.filter(p=>!q||p.name.includes(q)||p.old?.includes(q)||q.startsWith(p.name)||(p.old&&q.startsWith(p.old)))
    })
    const matched=computed(()=>f.calendar==='solar'&&+f.y===1988&&+f.m===4&&+f.d===25&&!f.unsure&&['06:30','06:58'].includes(f.time)&&f.place?.name===home.name&&f.gender==='男'&&!f.yearStart&&!f.lateZi)
    const nearLine=computed(()=>matched.value&&f.time==='06:58')
    const c=computed(()=>!nearLine.value?R.mao:f.solar?R.chen:R.maoLate)
    const timeText=computed(()=>!f.unsure?f.time:f.shichen?f.shichen.split(' ')[0]:'時間不詳')
    // 性格＝露在外面的三個天干（同一種合併）＋日支裡的主要力量。
    const traits=computed(()=>{
      const out=new Map<string,string[]>()
      for(const p of c.value.pillars)if(p.pos!=='日')out.set(p.god,[...(out.get(p.god)??[]),p.pos+'柱的'+p.gan])
      const shown=[...out].map(([god,at])=>({where:'別人容易看到的你',...R.gods[god],why:`${at.join('、')}對${R.dayMaster.name}來說是「${god}」，也就是${R.gods[god].is}。它露在天干，傳統上代表外顯的性格。`}))
      const [stem,god]=c.value.pillars[2].hidden[0]
      const inside=`日柱下面的${c.value.pillars[2].zhi}，裡面主要是${stem}，對${R.dayMaster.name}來說是「${god}」，也就是${R.gods[god].is}。日支傳統上代表內在需求。`
      const same=shown.find(t=>t.title===R.gods[god].title)
      if(same){same.where='裡外都看得到的你';same.why+=inside;return shown}
      return [...shown,{where:'你心裡的樣子',...R.gods[god],why:inside}]
    })
    const shownGods=computed(()=>[...new Set([...c.value.pillars.filter(p=>p.pos!=='日').map(p=>p.god),c.value.pillars[2].hidden[0][1]])])
    const pairs=computed(()=>R.pairs.filter(p=>p.of.every(g=>shownGods.value.includes(g))))
    // 命盤分頁
    const view=ref('report'), withNow=ref(true), luck=ref(R.nowStep)
    const nowCols=computed(()=>withNow.value?[R.luck10[R.nowStep],R.yearNow]:[])
    const years=computed(()=>R.liunian.filter(y=>y[0]>=R.steps[luck.value].from&&y[0]<=R.steps[luck.value].from+10))
    const groups=[['財星','正財','偏財'],['官殺','正官','七殺'],['印星','正印','偏印'],['比劫','比肩','劫財'],['食傷','食神','傷官']] // 庚金日主：木火土金水
    const sums=computed(()=>groups.map(([group,...g],i)=>({i,group,gods:c.value.counts.filter(x=>g.includes(x[0])).map(x=>x[0]+' '+x[1]).join('、')})))
    // 窄螢幕：十步大運可左右捲動，先捲到「現在」那一步。
    watch([done,view],()=>document.querySelectorAll<HTMLElement>('.rp-line,.rp-luck').forEach(row=>{
      const now=row.querySelector<HTMLElement>('.now')
      if(now)row.scrollLeft+=now.getBoundingClientRect().left-row.getBoundingClientRect().left-row.clientWidth/2+now.clientWidth/2
    }),{flush:'post'})
    async function toChart(){view.value='chart';await nextTick();document.querySelector('.rp-tabs')?.scrollIntoView();document.querySelector<HTMLElement>('.rp-tabs input:checked')?.focus({preventScroll:true})}
    async function toAsk(){view.value='ask';await nextTick();document.querySelector('.rp-tabs')?.scrollIntoView();document.querySelector<HTMLElement>('#ask-title')?.focus({preventScroll:true})}
    const nav=[['me','認識你'],['trait','性格'],['daily','日常'],['four','四個位置'],['el','五行'],['now','人生階段'],['year','今年明年']]
    function jump(id:string){document.getElementById('rp-'+id)?.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'})}
    const most=computed(()=>c.value.percent.indexOf(Math.max(...c.value.percent)))
    const least=computed(()=>c.value.percent.indexOf(Math.min(...c.value.percent)))
    function pick(p:typeof home){f.place=p;f.query=p.name;open.value=false;typed.value=false}
    function typing(){typed.value=true;f.place=null;active.value=0;open.value=true}
    function settle(){
      if(!f.place&&f.query.trim()&&hits.value.length===1)pick(hits.value[0])
      open.value=false
    }
    async function move(n:number){
      if(!open.value){open.value=true;return}
      active.value=(active.value+n+hits.value.length)%(hits.value.length||1)
      await nextTick()
      document.getElementById('rp-opt-'+active.value)?.scrollIntoView({block:'nearest'})
    }
    async function show(on:boolean){
      done.value=on;step.value=luck.value=R.nowStep;view.value='report'
      await nextTick()
      window.scrollTo(0,0)
      document.querySelector<HTMLElement>('.rp h1')?.focus({preventScroll:true})
    }
    function submit(){
      error.value=!date.value?'請檢查生日，例如 19880425。':
        !f.unsure&&!f.time?'請填出生時間；不知道的話，勾選「不確定幾點」。':
        !f.place?'請從清單選出生地。':
        !f.gender?'請選擇性別。':''
      if(!error.value)show(true)
    }
    async function demo(time:string){Object.assign(f,sample,options,{clock:time.replace(/^0/,'')});await nextTick();error.value='';show(true)}
    return {R,f,done,error,open,active,step,hits,dateRead,timeRead,fixClock,lateZi,noEffect,showExpert,changed,resetAll,fill,matched,nearLine,c,timeText,traits,shownGods,pairs,nav,jump,view,withNow,nowCols,luck,years,sums,toChart,toAsk,most,least,pick,typing,settle,move,submit,demo,edit:()=>show(false)}
  }
})
const ZiweiPage = defineComponent({
  template:ziweiTemplate,
  setup(){
    const s=usePreview(), sel=ref('申')
    const charted=computed({get:()=>s.charted,set:v=>{s.charted=v}})
    const at=(zhi:string,n:number)=>E.branches[(E.branches.indexOf(zhi)+n)%12]
    const trine=computed(()=>[at(sel.value,4),at(sel.value,6),at(sel.value,8)])
    const focus=computed(()=>E.palaces.find(p=>p.zhi===sel.value)!)
    const name=(zhi:string)=>E.palaces.find(p=>p.zhi===zhi)!.name
    const trineList=computed(()=>[`對宮 ${name(trine.value[1])}`,`三合 ${name(trine.value[0])}`,`三合 ${name(trine.value[2])}`])
    return {charted,sel,trine,focus,trineList,...E}
  }
})
const YuanchenPage = defineComponent({
  template:yuanchenTemplate,
  setup(){
    const s=usePreview(), y=s.ycg
    const step=ref(0), reached=ref(0), pick=ref('lamp'), favorite=ref(''), likes=ref<Record<string,boolean>>({})
    const zoneIndex=computed(()=>E.zones.findIndex(z=>z.id===pick.value))
    const zone=computed(()=>E.zones[zoneIndex.value])
    async function go(i:number){
      step.value=i; reached.value=Math.max(reached.value,i)
      await nextTick()
      document.querySelector<HTMLElement>('.steps')?.scrollIntoView({block:'start',behavior:'smooth'})
      document.querySelector<HTMLElement>('.ycg h2[tabindex]')?.focus({preventScroll:true})
    }
    function choose(id:string){pick.value=id}
    function step2(d:number){pick.value=E.zones[(zoneIndex.value+d+11)%11].id}
    function restart(){Object.assign(y,{agree:false,answers:E.questions.map(q=>q[4] as number),tags:[],story:E.story});reached.value=0;go(0)}
    return {y,step,reached,go,pick,zone,zoneIndex,choose,step2,favorite,likes,restart,
      stepNames:['開始之前','近況問卷','用你的話說','你的元辰宮'],...E}
  }
})

const app = createApp({
  template,
  setup(){
    const s=usePreview(), modal=ref<HTMLDialogElement>(), view=ref(0)
    const item=computed(()=>paths[view.value])
    const canvas=ref<HTMLCanvasElement>(), exit=ref<HTMLButtonElement>(), enter=ref<HTMLButtonElement>()
    const motion=matchMedia('(prefers-reduced-motion: reduce)')
    const playing=ref(!motion.matches), cinema=ref(false), reading=ref(false)
    let scene:ReturnType<typeof river>|undefined
    let resume=false
    motion.addEventListener('change',e=>{if(e.matches){playing.value=false;resume=false}})
    watch(canvas,(el,_,cleanup)=>{
      if(!el)return
      scene=river(el)
      scene.play(playing.value && !reading.value)
      cleanup(()=>{scene?.destroy();scene=undefined})
    },{flush:'post'})
    watch([playing,reading],()=>scene?.play(playing.value&&!reading.value))
    function splash(e:PointerEvent){
      const rect=canvas.value!.getBoundingClientRect()
      scene?.touch(e.clientX-rect.left,e.clientY-rect.top)
    }
    async function voyage(on:boolean){
      if(on&&!cinema.value)resume=playing.value
      cinema.value=on
      playing.value=on||resume
      await nextTick()
      scene?.enter(on)
      ;(on?exit:enter).value?.focus({preventScroll:true})
    }
    async function show(id:number){
      reading.value=true
      view.value=id
      await nextTick()
      const d=modal.value!
      if(!d.open) d.showModal()
      d.scrollTop=0
      d.querySelector('h2')?.focus()
    }
    function go(i:number){
      modal.value?.open && modal.value.close()
      location.hash='#/'+routes[i]
    }
    window.addEventListener('hashchange',async()=>{
      s.route=parseRoute()
      if(cinema.value)voyage(false)
      window.scrollTo(0,0)
      await nextTick()
      document.querySelector<HTMLElement>(s.route==='home'?'.poem h1':'.mod h1')?.focus({preventScroll:true})
    })
    window.addEventListener('keydown',e=>{
      if(s.route!=='home')return
      if(cinema.value){
        if(e.key==='Escape')voyage(false)
        return
      }
      if(modal.value?.open || e.altKey || e.ctrlKey || e.metaKey ||
          (e.target as HTMLElement)?.closest('input,textarea,select,[contenteditable]')) return
      if(['ArrowLeft','ArrowRight'].includes(e.key)){
        e.preventDefault()
        s.change(s.variant+(e.key==='ArrowLeft'?-1:1))
      }
    })
    function home(){
      if(s.route==='home')s.change(0)
      else location.hash='#/'
    }
    function skipToMain(){
      const m=document.getElementById('main')
      m?.querySelector<HTMLElement>('h1')?.focus()
    }
    return {s,paths,routes,show,go,home,skipToMain,modal,view,item,canvas,cinema,playing,voyage,splash,reading,enter,exit}
  }
})
app.component('medallion',{props:{index:Number},template:medallion})
  .component('icon',Icon).component('mod-head',ModHead).component('birth-form',BirthForm)
  .component('bazi-page',BaziPage).component('report-page',ReportPage).component('bazi-full',BaziFull).component('bazi-books',BaziBooks).component('ask-ai',AskAi).component('ziwei-page',ZiweiPage).component('yuanchen-page',YuanchenPage).component('switcher',Switcher).use(createPinia()).mount('#app')
