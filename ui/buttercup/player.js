import {draw,clip,duration,look} from './scene.js'
const id = name => document.getElementById(name)
const canvas=id('replay'), ctx=canvas.getContext('2d')
const clock=t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0')
function paint(t){
  const {a,tick,served}=draw(t)
  ctx.drawImage(id('stage'),0,0)
  const y=756
  ctx.fillStyle='#2b201f'
  ctx.fillRect(0,y,960,72)
  ctx.fillStyle=look.coat
  ctx.fillRect(0,y,10,72)
  const v=a.arguments
  let call=a.name+'('+(v.ingredient||v.seconds||v.order_id||v.recipe_id||'')+')'
  if(served===4)call='Kitchen complete'
  ctx.font='bold 30px Menlo, monospace'
  ctx.textAlign='left'
  ctx.fillStyle='#fff6d9'
  ctx.fillText(call,30,y+47)
  ctx.textAlign='right'
  ctx.font='bold 27px "Arial Rounded MT Bold", sans-serif'
  ctx.fillStyle='#ffcb74'
  ctx.fillText(served+' / 4 served',791,y+46)
  ctx.fillStyle='#fff6d9'
  ctx.font='bold 30px Menlo, monospace'
  ctx.fillText(clock(tick),932,y+47)
  return {tick,served,call}
}
const seek=id('seek'), toggle=id('play')
let time=0, running=false, last=performance.now()
seek.max=duration
id('replay').setAttribute('aria-label',clip.model+' replay with a '+look.animal+' chef')
for(const link of document.querySelectorAll('a')){
  if(link.textContent===clip.model)link.setAttribute('aria-current','page')
}
addEventListener('hashchange',()=>location.reload())
function show(t){
  time=Math.min(duration,Math.max(0,t))
  seek.value=time
  const state=paint(time)
  seek.setAttribute('aria-valuetext',state.call+' at '+clock(state.tick))
  if(time>=duration)setPlaying(false)
  return state
}
function setPlaying(on){
  if(on && time>=duration)show(0)
  running=on
  toggle.textContent=on?'Pause':time>=duration?'Replay':'Play'
  last=performance.now()
}
function step(now){
  if(running)show(time+Math.min(.1,Math.max(0,now-last)/1000)*Number(id('speed').value))
  last=now
  requestAnimationFrame(step)
}
seek.oninput=()=>{show(+seek.value);setPlaying(false)}
toggle.onclick=()=>setPlaying(!running)
canvas.onclick=toggle.onclick
addEventListener('keydown',e=>{
  if(e.code==='Space' && e.target===document.body){e.preventDefault();toggle.click()}
})
show(0)
window.replay={show,duration,model:clip.model,animal:look.animal,actions:clip.actions}
requestAnimationFrame(step)
