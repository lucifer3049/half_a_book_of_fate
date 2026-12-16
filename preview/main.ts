// Three independent homepage studies, switchable with ?variant=A, B or C.
import { createApp, defineComponent, ref, computed, nextTick, watch } from 'vue'
import { river } from './river'
import { createPinia, defineStore } from 'pinia'
import template from './page.html'
import medallion from './medallion.html'
import birthTemplate from './birth.html'
import baziTemplate from './bazi.html'
import ziweiTemplate from './ziwei.html'
import yuanchenTemplate from './yuanchen.html'
import * as E from './eastern'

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
type Route = 'home' | typeof routes[number]
const parseRoute = ():Route => {
  const r=location.hash.replace(/^#\/?/,'')
  return (routes as readonly string[]).includes(r) ? r as Route : 'home'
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
      document.querySelector<HTMLElement>(s.route==='home'?'.poem h1':'.mod-head h1')?.focus({preventScroll:true})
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
  .component('bazi-page',BaziPage).component('ziwei-page',ZiweiPage).component('yuanchen-page',YuanchenPage).component('switcher',Switcher).use(createPinia()).mount('#app')
