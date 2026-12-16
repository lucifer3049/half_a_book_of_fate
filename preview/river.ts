import gorge from './art/dawn.png'
import pine from './art/isle.png'
import cliff from './art/crag.png'

type Brush = CanvasRenderingContext2D
const {sin,cos,PI}=Math
const tau=2*PI
const clamp=(x:number)=>Math.min(1,Math.max(0,x))
const ease=(x:number)=>clamp(x)**2*(3-2*clamp(x))
function random(seed:number){
  return ()=>((seed=Math.imul(1664525,seed)+1013904223|0)>>>0)/4294967296
}
const images=[gorge,pine,cliff].map(src=>{const img=new Image();img.src=src;return img})
const ready=Promise.all(images.map(img=>img.decode()))

function surface(w:number,h:number){
  const el=document.createElement('canvas')
  el.width=w
  el.height=h
  return el.getContext('2d')!
}

// A wisp consists of overlapping translucent brush deposits. Cache it once.
function wash(){
  const c=surface(720,160),rng=random(821)
  c.scale(1,.33)
  for(let i=0;i<140;i++){
    const a=rng()*tau, r=rng(), x=360+235*r*cos(a), y=240+100*r*sin(a)
    const g=c.createRadialGradient(x,y,0,x,y,40+rng()*83)
    g.addColorStop(0,'rgba(240,242,240,.15)')
    g.addColorStop(1,'rgba(230,237,238,0)')
    c.fillStyle=g
    c.fillRect(x-125,y-125,250,250)
  }
  return c.canvas
}
const mist=wash()

// The lantern and distant lit windows share the same pool of warm light.
function lamplight(){
  const c=surface(96,96)
  const light=c.createRadialGradient(48,48,0,48,48,48)
  light.addColorStop(0,'#fff9d0')
  light.addColorStop(.09,'#ffe4a8dc')
  light.addColorStop(.32,'#ffbd7066')
  light.addColorStop(1,'#ff9d5100')
  c.fillStyle=light;c.fillRect(0,0,96,96)
  return c.canvas
}
const lamp=lamplight()
const windows=[[.825,.473],[.853,.458],[.799,.488],[.912,.332],[.912,.29],[.743,.51],[.637,.683]]

function line(c:Brush,x:number,y:number,x2:number,y2:number,width:number,color:string){
  c.strokeStyle=color;c.lineWidth=width;c.beginPath();c.moveTo(x,y);c.lineTo(x2,y2);c.stroke()
}

// Local boat coordinates. The oar pivots at the gunwale, the pennant trails the mast.
function skiff(c:Brush,t:number){
  const ink='#2e393b'
  function paint(path:string,color=ink){c.fillStyle=color;c.fill(new Path2D(path))}
  paint('M-107 -17 Q-85 -10 -57 -11 Q41 -8 81 -14 Q98 -15 111 -24 Q102 -10 78 -3 Q10 3 -77 -1 Q-98 -4 -107 -17')
  paint('M-97 -13 Q-50 -7 23 -10 L87 -14 Q56 -8 -31 -7 L-90 -10Z','#af8151')
  paint('M-73 -12 Q-70 -39 -54 -39 L-2 -39 Q14 -39 14 -11Z','#49392a')
  paint('M-73 -12 Q-70 -38 -55 -39 L-2 -39 Q-11 -38 -16 -16Z','#82664a')
  for(let i=0;i<9;i++){
    c.lineWidth=i%3===0?2:.8;c.strokeStyle=i%3===0?ink:'#c69c66'
    c.beginPath();c.moveTo(-55+i*6.5,-39);c.quadraticCurveTo(-68+i*6.5,-36,-70+i*6.5,-12);c.stroke()
  }
  paint('M-14 -11 Q-10 -35 -2 -35 Q10 -35 11 -11Z')
  line(c,-51,-37,-54,-76,1.9,ink)
  c.beginPath();c.moveTo(-54,-74)
  const flutter=(i:number)=>sin(t*4-i*.34)*i*.19+sin(t*2.3-i*.55)*i*.06
  for(let i=0;i<=28;i++)c.lineTo(-54-i*1.25,-74+flutter(i)+i*.17)
  for(let i=28;i>=0;i--)c.lineTo(-54-i*1.25,-63+flutter(i)-i*.21)
  c.fillStyle='#a85240';c.fill()
  const glow=19+1.7*sin(t*2.1)+sin(t*3.9)
  c.drawImage(lamp,-glow,-20-glow,glow*2,glow*2)
  // A lone, anonymous boatman in a reed hat.
  c.save();c.translate(43,-12)
  c.rotate(.035*sin(t*2))
  paint('M-13 1 Q-7 -9 -7 -21 L-9 -28 Q-7 -34 -2 -35 L4 -34 L9 -29 L13 -20 L7 -18 L7 -10 L12 1Z')
  paint('M-5 -32 L1 -28 L-8 -4 L-2 -24Z','#937555')
  paint('M-5 -41 L5 -42 L4 -35 L0 -32 L-5 -35Z')
  paint('M-15 -40 L0 -48 L15 -41 Q3 -38 -15 -40')
  line(c,-12,-41,12,-42,1,'#956947')
  const oar=sin(t*1.95), hand=8+oar*6
  line(c,2,-30,hand,-22,5,ink)
  line(c,hand-9,-28,hand+47+oar*9,14+cos(t*1.95)*4,1.75,ink)
  c.restore()
  line(c,25,-12,28,-24,1,ink)
  line(c,75,-14,78,-22,1,ink)
  line(c,28,-23,78,-22,1,ink)
}

// Each wing has a shoulder, an elbow and an independently delayed primary tip.
function flock(c:Brush,w:number,h:number,t:number,travel:number){
  const rng=random(41)
  for(let i=0;i<7;i++){
    const z=.49+rng()*.39, offset=i%2?-1:1
    const u=(.41+t*.022+travel*.12)%1
    const x=w*(1.35-u*1.76)+h*i*.049,y=h*(.21+offset*.016*i+.027*sin(t*.82+i*.6)+rng()*.025)
    const beat=t*(4.2+rng()*1.3)+i*1.7, glide=.25+.75*ease(.65+sin(.85*t+i*.23))
    const elbow=sin(beat)*5*glide,tip=sin(beat-.85)*10*glide-3
    c.save();c.translate(x,y);c.scale(z*h/530,z*h/530)
    c.rotate(.14*sin(i+t*.72));c.fillStyle='#273b43a8'
    c.beginPath();c.ellipse(0,0,5,1.15,.08,0,tau);c.fill()
    for(const side of [-1,1]){
      c.save();c.scale(side,1);c.beginPath();c.moveTo(-2,0)
      c.quadraticCurveTo(4,elbow-3,12,tip)
      c.quadraticCurveTo(6,elbow,1,1.1);c.fill();c.restore()
    }
    c.restore()
  }
}

function wake(c:Brush,x:number,y:number,size:number,t:number){
  const rng=random(75)
  c.save();c.translate(x,y);c.scale(size,size)
  for(let i=0;i<95;i++){
    const p=(rng()+t*.38)%1
    const s=i%2===0?1:-1
    const dx=89-p*374,dy=s*(1+p*(8+rng()*11))+2*sin(i+p*6)
    c.globalAlpha=(1-p)**1.2
    line(c,dx,dy,dx-8-rng()*38,dy+s*.8,rng()*1.9+.6,i%4?'#fff9df':'#765f48')
  }
  c.restore()
}

function reeds(c:Brush,x:number,h:number,size:number,t:number){
  const rng=random(52)
  c.save();c.translate(x,h);c.scale(size,size)
  c.fillStyle='#31515877'
  for(let i=0;i<85;i++){
    const a=(rng()-.5)*350, tall=(1-Math.abs(a)/195)*rng()*138
    const lean=(rng()-.35)*100+sin(t*1.4+i*.12)*tall*.06
    c.beginPath();c.moveTo(a-3,5);c.quadraticCurveTo(a+lean*.25,-tall*.8,a+lean,-tall)
    c.quadraticCurveTo(a+lean*.3,-tall*.8,a+2,5);c.fill()
    if(i%5===0){
      c.beginPath();c.ellipse(a+lean,-tall,2.2,11,lean*.011,0,tau);c.fill()
    }
  }
  c.restore()
}

export function river(canvas:HTMLCanvasElement){
  const c=canvas.getContext('2d',{alpha:false})!
  const boat=surface(260,100)
  const [sky,isle,peak]=images
  const skyTone=surface(48,2)
  const waterTone=surface(80,2)
  let w=0,h=0,ratio=1,active=true,onScreen=false,loaded=false,disposed=false
  let frame=0,last=0,time=0,cinema=false
  const ripples:{x:number,y:number,born:number}[]=[]
  function render(){
    if(!loaded || !w || !h)return
    const t=time*.78, portrait=w/h<1.34
    const travel=cinema?ease(time/24):0
    const start=1-Math.exp(-t*.36)
    const drift=cinema?travel:.1*start+.025*sin(t*.18)
    const skyH=cinema ? Math.min(h*.93,w*.86) : Math.min(h*.93,w*(portrait ? .595 : .54))
    const skyW=skyH*3
    const horizon=h*(cinema?.798:.815)
    const sunX=Math.max(w-skyW*.345,w*((portrait ? (cinema ? .56 : .616) : .631)-.025*drift+.006*cos(t*.15)))
    const skyY=horizon-skyH*.866
    const bank=horizon+h*.065
    const x0=sunX-.654*skyW
    c.setTransform(ratio,0,0,ratio,0,0)
    c.fillStyle='#f1ece6';c.fillRect(0,0,w,h)
    // Extend only the broad colour washes, never magnify individual paper fibres.
    if(skyY>0)c.drawImage(skyTone.canvas,x0,0,skyW,skyY+1)
    if(x0>0)c.drawImage(sky,0,0,sky.width*.09,sky.height,0,skyY,x0+1,skyH)
    c.drawImage(sky,x0,skyY,skyW,skyH)
    if(skyY>24){
      const haze=c.createLinearGradient(0,0,0,skyY+skyH*.09)
      haze.addColorStop(0,'#e4e6ebe8');haze.addColorStop(.72,'#eddcd780')
      haze.addColorStop(1,'#efded700')
      c.fillStyle=haze;c.fillRect(0,0,w,skyY+skyH*.09)
      c.drawImage(mist,w*(-.28+.07*sin(t*.18)),skyY*.34,w*1.3,skyY*.56)
    }
    const bottom=skyY+skyH
    if(bottom<h&&x0>0)c.drawImage(waterTone.canvas,0,0,7,2,0,bottom-1,x0+1,h-bottom+2)
    if(bottom<h)c.drawImage(waterTone.canvas,x0,bottom-1,skyW,h-bottom+2)
    windows.forEach(([x,y],i)=>{
      const r=skyH*(.045+.009*sin(i*7+t*1.6))
      c.globalAlpha=.61+.23*cos(i+t*1.22)
      c.drawImage(lamp,x0+skyW*x-r,skyY+skyH*y-r,2*r,2*r)
    })
    c.globalAlpha=1
    const height=portrait?h*.68:h
    function mountain(x:number,scale:number,opacity:number,mirror=false){
      const ph=height*scale,pw=ph*.68
      c.save();c.translate(x,horizon+.073*ph);if(mirror)c.scale(-1,1)
      c.globalAlpha=opacity
      c.drawImage(peak,-pw*.5,-ph,pw,ph)
      c.restore()
    }
    // Further banks have less screen velocity. The foreground passes out of shot.
    mountain(w*(.514-drift*.19),.36,.16,true)
    if(cinema){
      mountain(w*(1.25-drift*.23),.86,.45)
      mountain(w*(.24-drift*.5),.84,.40,true)
    }else{
      mountain(w*(1.097-drift*.11),.65,.24)
    }
    for(let i=0;i<13;i++){
      const u=(.08*i+t*(.009+i%3*.003)+.3*drift)%1
      const mw=w*(.39+.06*(i%4)),mh=height*(.13+.07*(i%3))
      c.globalAlpha=.45
      c.drawImage(mist,w*1.25-u*w*1.55-mw*.5,horizon-height*(.07+.29*(i%5)/5)-mh*.5,mw,mh)
    }
    c.globalAlpha=1
    const fog=c.createLinearGradient(0,horizon-height*.17,0,horizon+height*.09)
    fog.addColorStop(0,'#e2e8eb00');fog.addColorStop(.62,'#eff0edd1');fog.addColorStop(1,'#e0e7eb00')
    c.fillStyle=fog;c.fillRect(0,horizon-height*.17,w,height*.26)
    const iw=height*(cinema?.85:.60)
    const passage=cinema ? ease((time-4)/18) : drift
    const ix=w*(.979-.5*drift)-iw*.55-(cinema ? passage*(w*.52+iw*.49) : 0)
    const iy=horizon+.008*h
    c.globalAlpha=cinema?.61:.49
    c.drawImage(isle,ix,iy-iw*.456,iw,iw*.5)
    c.globalAlpha=.6
    c.drawImage(mist,ix-iw*.3+sin(t*.24)*iw*.12,iy-iw*.16,iw*1.36,iw*.24)
    // Screen-space reflection of the actual shoreline, broken up by moving ripples.
    const strip=Math.max(1,1.6/ratio)
    for(let d=1;d<Math.min(iw*.3,h-iy);d+=strip){
      const sx=sin(d*.68+t*1.5)*d*.13+sin(d*2.38-t*2)*3
      c.globalAlpha=.19*Math.exp(-d/(h*.069))*(.74+.25*sin(4*d+t))
      c.drawImage(isle,0,isle.height*.91-d*isle.width/iw,isle.width,strip*isle.width/iw,ix+sx,iy+d,iw,strip+.5)
    }
    c.globalAlpha=1
    const rng=random(83)
    for(let i=0;i<380;i++){
      const r=rng(), y=horizon+(h-horizon)*r
      const x=i%3?sunX+(rng()-.5)*height*(.13+r*.45):w*rng()
      c.globalAlpha=(.32+.26*sin(t*(1.2+rng()*2)+i))*clamp((1-r)*1.4)
      const pos=x+7*sin(t+i)
      line(c,pos,y,pos+(2+18*rng())*height/470,y,.35+1.6*rng(),i%7===0?'#9a785c':'#fffbe9')
    }
    c.globalAlpha=1
    c.save()
    if(!cinema&&portrait)c.translate(0,skyY*.58)
    flock(c,w,height,t,travel)
    c.restore()
    const bx=w*(cinema ? .235+.49*travel+.05*start+.015*sin(.29*t) : (portrait ? .46 : .493)+.122*start+.041*sin(.21*t))
    const by=bank+.013*h+.85*sin(t*2.05)
    const scale=Math.min(w*.255,Math.max(102,height*(cinema?.277:.327)))/218
    boat.clearRect(0,0,260,100)
    boat.save();boat.translate(130,86);skiff(boat,t);boat.restore()
    wake(c,bx,by,scale,t)
    c.save();c.translate(bx,by);c.rotate(.009*sin(1.9*t+.3));c.scale(scale,scale)
    c.drawImage(boat.canvas,-130,-86)
    for(let i=1;i<74;i+=2){
      c.globalAlpha=.46*(1-i/78)*(.7+.27*sin(t*3+i))
      c.drawImage(boat.canvas,0,86-i,260,2,-130+sin(i*3+t*2)*(1+i*.115),i*.88,260,2)
    }
    c.restore()
    for(const drop of ripples){
      const age=time-drop.born
      if(age<0||age>2.2)continue
      for(let j=0;j<3;j++){
        const r=age*62-j*13
        if(r<0)continue
        c.globalAlpha=.73*(1-age/2.2);c.lineWidth=1
        c.strokeStyle=j===1?'#87745d':'#fffdf1';c.beginPath()
        c.ellipse(w*drop.x,h*drop.y,r,r*.126,0,0,tau);c.stroke()
      }
    }
    c.globalAlpha=1
    reeds(c,w*(.09-drift*.87),h,height/525,t)
    if(cinema){
      reeds(c,w*(1.18-travel*1.56),h,height/715,t)
      reeds(c,w*(2.16-travel*1.1),h,height/540,t)
    }
    // The camera catches scattered red and ochre leaves from an unseen near bank.
    for(let i=0;i<6;i++){
      const z=rng(),v=(t*(.042+.021*z)+rng())%1
      const x=w*((rng()+1.7-v*.62-drift*(.44+z*.5))%1.55-.2)+sin(v*14+i)*21
      const y=h*(v*1.24-.12)-15*cos(11*v+i)
      if(y>h*.986)continue
      const k=(.3+z*.84)*Math.min(1.4,height/420)
      c.save();c.translate(x,y);c.rotate(4*v+sin(t*1.35+i)*1.1)
      c.scale(k,k*(.27+.73*Math.abs(cos(t*2+i))))
      c.globalAlpha=.4*clamp((h*.986-y)/30)
      c.fillStyle=i%3?'#aa4523':'#967037'
      c.beginPath();c.moveTo(-7,0);c.quadraticCurveTo(2,-6,8,0);c.quadraticCurveTo(1,4,-7,0);c.fill()
      c.restore()
    }
  }
  function tick(now:number){
    if(last===0||now-last>=1000/46){
      if(last) time+=Math.min(.085,(now-last)/1000)
      last=now
      render()
      const verse=String(Math.min(4,1+Math.floor(time/5.1)))
      if(cinema&&canvas.dataset.verse!==verse)canvas.dataset.verse=verse
    }
    frame=requestAnimationFrame(tick)
  }
  function sync(){
    cancelAnimationFrame(frame);last=0
    if(!disposed&&active&&onScreen&&!document.hidden&&loaded)frame=requestAnimationFrame(tick)
  }
  function resize(){
    w=canvas.clientWidth;h=canvas.clientHeight
    ratio=Math.min(devicePixelRatio,2,2150/Math.max(w,h))
    canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio)
    render()
  }
  const ro=new ResizeObserver(resize)
  const io=new IntersectionObserver(([entry])=>{onScreen=entry.isIntersecting;sync()})
  ro.observe(canvas);io.observe(canvas)
  document.addEventListener('visibilitychange',sync)
  ready.then(()=>{
    if(disposed)return
    skyTone.drawImage(sky,0,0,sky.width,12,0,0,48,2)
    waterTone.drawImage(sky,0,sky.height-14,sky.width,14,0,0,80,2)
    loaded=true;resize();canvas.classList.add('painted');sync()
  })
  return {
    play(value:boolean){active=value;sync()},
    enter(value:boolean){
      cinema=value;time=0;last=0;ripples.length=0;canvas.dataset.verse='1';resize()
    },
    touch(x:number,y:number){
      if(!active||y<h*.816)return
      if(ripples.length>7)ripples.shift()
      ripples.push({x:x/w,y:y/h,born:time})
    },
    destroy(){
      disposed=true;sync();ro.disconnect();io.disconnect()
      document.removeEventListener('visibilitychange',sync)
    }
  }
}
