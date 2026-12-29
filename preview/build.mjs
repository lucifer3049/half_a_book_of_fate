import {readFileSync,writeFileSync} from 'node:fs'
import {build} from 'esbuild'
import {fileURLToPath} from 'node:url'
process.chdir(fileURLToPath(new URL('.', import.meta.url)))
const read = path => readFileSync(path, 'utf8')
const b64 = path => readFileSync(path).toString('base64')
const js = await build({
  absWorkingDir:process.cwd(), entryPoints:['main.ts'], bundle:true, write:false, minify:true, loader:{'.html':'text','.png':'dataurl'},
  alias:{vue:'vue/dist/vue.esm-bundler.js'},
  define:{'process.env.NODE_ENV':'"production"',__VUE_OPTIONS_API__:'true',__VUE_PROD_DEVTOOLS__:'false',__VUE_PROD_HYDRATION_MISMATCH_DETAILS__:'false'}
})
function fonts(name,weight,content){
  const dir = 'node_modules/@fontsource/'+name+'/'
  const cps = new Set([...content].map(c=>c.codePointAt(0)))
  const blocks = read(dir+weight+'.css').match(/@font-face\s*{[^}]+}/g)
  return '/* '+read(dir+'LICENSE')+' */\n'+blocks.filter(block=>
    block.match(/U\+[\da-f-]+/gi)?.some(range=>{
      const [start,end=start]=range.slice(2).split('-').map(x=>parseInt(x,16))
      for(let i=start;i<=end;i++) if(cps.has(i))return true
      return false
    })
  ).map(block=>block.replace(/src: url\(\.\/(.+?woff2)\).+?;/,(_,file)=>'src:url(data:font/woff2;base64,'+b64(dir+file)+') format("woff2");')).join('\n')
}
// Every character the inner pages can show, so the subset fonts cover them.
const pages=['page.html','main.ts','eastern.ts','birth.html','bazi.html','report.html','report.ts','ask.html','ask.ts','bazi-full.html','bazi-full.ts','bazi-full.data.json','bazi-books.html','bazi-books.ts','ziwei.html','yuanchen.html'].map(read).join('')
const type=fonts('iansui',400,pages+'半卷讀命，由你寫。選一張有感覺的圖從在意事開始朝辭白帝彩雲間千里江陵一日還兩岸猿聲啼不住輕舟已過萬重山早發白帝城李白唐')+
  fonts('noto-serif-tc',600,pages+'半卷命書首頁八字命盤紫微斗數元辰宮從何開始東方理出發，換個角度認識自己。今夜想讀懂什麼？關於哪裡選主題看看其他')
const css=(read('style.css')+'\n'+read('tang.css')+'\n'+read('module.css')+'\n'+read('report.css')+'\n'+read('ask.css')+'\n'+read('bazi-full.css')+'\n'+read('bazi-books.css')).replace(/url\((art\/\w+\.(png|svg))\)/g,
  (_,name,format)=>'url(data:image/'+(format==='svg'?'svg+xml':'png')+';base64,'+b64(name)+')')
writeFileSync('index.html','<!doctype html><html lang="zh-Hant-TW"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>半卷命書｜三款首頁預覽</title><style>'+type+css+'</style></head><body><div id="app"></div><script>'+js.outputFiles[0].text.replace(/<\/script/gi,'<\\/script')+'</script></body></html>')
