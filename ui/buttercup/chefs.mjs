// Visual identity is derived from the replay, never sent to a model.
const uniforms = {
  panda:  {fur:'#fffaf0', paw:'#24232e', coat:'#08866e'},
  fox:    {fur:'#eb6327', paw:'#56312a', coat:'#b73821'},
  rabbit: {fur:'#adacfd', paw:'#dedaff', coat:'#325adb'},
  tabby:  {fur:'#f7a33a', paw:'#fff1cf', coat:'#833ea7'}
}
const legacy = {Sol:'GPT-6.2 Sol', Terra:'GPT-6.1 Terra', Luna:'GPT-6 Luna',
  Neon:'Gemini 4 Neon', Haiku:'Claude Haiku 5.5', Flash:'DeepSeek V4.1 Flash'}
export function identity(clip) {
  const name = clip.model || legacy[clip.nickname] || clip.nickname || 'ChowBench'
  const animal = /openai|gpt[- ]|^o[134]\b/i.test(name) ? 'panda'
    : /claude|anthropic/i.test(name) ? 'fox'
    : /gemini|google/i.test(name) ? 'rabbit' : 'tabby'
  return {animal, name, ...uniforms[animal]}
}

// Use the former flower's tint and center the painted glyphs on the tiles.
export function floorStamp(ctx,w,h,{name}) {
  ctx.save()
  ctx.scale(w/1000,h/1000)
  ctx.strokeStyle='#337962'
  ctx.globalAlpha=.69
  for (const edge of [22,39]) {
    ctx.lineWidth=edge===22?5:3
    ctx.strokeRect(edge,edge,1000-2*edge,1000-2*edge)
  }

  ctx.translate(500,500)
  ctx.font='52px "Arial Rounded MT Bold", "Trebuchet MS", sans-serif'
  ctx.textAlign='center'
  ctx.textBaseline='alphabetic'
  const {actualBoundingBoxLeft:left, actualBoundingBoxRight:right,
         actualBoundingBoxAscent:top, actualBoundingBoxDescent:bottom}=ctx.measureText(name)
  const fit=Math.min(1,660/(left+right))
  ctx.scale(fit,fit)
  ctx.fillStyle='#2c8166'
  ctx.globalAlpha=.75
  ctx.fillText(name,(left-right)/2,(top-bottom)/2)
  ctx.restore()
}

// Small enamel emblems on both faces of the toque. No lettering on the chef.
function badge(ctx,w,h,{animal,coat}) {
  const tau=2*Math.PI
  ctx.translate(w/2,h/2);ctx.scale(w/100,h/100)
  function spot(x,y,r,c) {
    ctx.fillStyle=c;ctx.beginPath();ctx.arc(x,y,r,0,tau);ctx.fill()
  }
  spot(0,0,49,'#ffcf74');spot(0,0,44,coat)
  ctx.fillStyle=ctx.strokeStyle='#fffef4'
  if(animal==='panda'){
    ctx.lineWidth=6
    for(let i=0;i<6;i++){
      ctx.rotate(tau/6);ctx.beginPath();ctx.moveTo(0,-13);ctx.lineTo(16,-22)
      ctx.bezierCurveTo(31,-30,43,0,22,7);ctx.lineTo(11,11);ctx.stroke()
    }
  }else if(animal==='fox'){
    for(let i=0;i<12;i++){
      ctx.rotate(tau/12);ctx.fillRect(-3.6,-34+(i%2)*5,7.2,35)
    }
  }else if(animal==='rabbit'){
    ctx.beginPath();ctx.moveTo(0,-36)
    for(let i=0;i<4;i++){
      ctx.quadraticCurveTo(5,-5,36,0);ctx.rotate(tau/4)
    }
    ctx.fill()
  }else{
    spot(0,10,15,'white')
    for(const s of [-1,1]){spot(s*10,-17,7,'white');spot(s*24,-3,6,'white')}
  }
}

export function makeAnimal(body,look,{g,ball,box,cyl,ring,line,label,batch}) {
  const {animal,fur,paw,coat}=look
  const panda=animal==='panda',fox=animal==='fox',rabbit=animal==='rabbit',cat=animal==='tabby'
  const black='#21212b',cream='#fff6de',pink='#ff938a',stripe='#b14c1c'
  const feet=[],arms=[],ears=[]
  for (const s of [-1,1]){
    const foot=g(body,s*.143,.106,.023)
    feet.push(foot)
    ball(foot,black,0,0,0,.131,.102,.165)
    const hand=g(body,s*.265,.41,0)
    arms.push(hand)
    ball(hand,cream,s*.034,0,.058,.12,.119,.15)
    ball(hand,coat,s*.04,0,.128,.118,.119,.071)
    ball(hand,paw,s*.046,.019,.185,.101,.105,.119)
  }
  ball(body,cream,0,.346,0,.319,.294,.287)
  ball(body,coat,0,.295,0,.332,.213,.31)
  ring(body,coat,0,.539,0,.278,.05)
  for(const s of [-1,1]){
    const bib=g(body,0,.357,s*.253)
    bib.rotation.order='YXZ';bib.rotation.y=s<0?Math.PI:0;bib.rotation.x=-.36
    box(bib,coat,0,0,0,.42,.302,.13,.06)
    for(const d of [-1,1])ball(bib,'+#f7b642',d*.134,.079,.062,.027)
    if(s===1){
      box(bib,cream,0,-.063,.063,.227,.111,.036,.017)
      box(bib,coat,0,-.035,.085,.211,.012,.01,.004)
    }
  }
  const head=g(body,0,.82,0),face=g(head),eyes=g(head)
  ball(face,fur,0,0,0,.43,.362,.354)
  for(const s of [-1,1]){
    const ear=g(head,s*(rabbit?.29:.316),rabbit?.22:.241,-.01)
    ears.push(ear)
    if(panda){
      ball(ear,black,0,.014,0,.153,.142,.116)
      ball(ear,'#57434a',0,.007,.072,.087,.075,.053)
      ball(face,black,s*.164,.01,.313,.104,.134,.048).rotation.z=s*.53
    }else if(rabbit){
      ball(ear,fur,0,.183,0,.107,.311,.092)
      ball(ear,'#ff94af',0,.199,.042,.067,.242,.063)
      ball(ear,'#fff5f3',0,.436,0,.065,.074,.06)
    }else{
      const h=fox?.391:.298
      cyl(ear,fur,0,.056,0,.024,h,.177,10).scale.z=.72
      cyl(ear,pink,0,.04,.067,.012,h*.58,.11,10).scale.z=.54
      if(fox)cyl(ear,'#48232b',0,.207,0,.02,.102,.067,10).scale.z=.78
      if(fox)ball(face,cream,s*.199,-.12,.241,.206,.108,.099).rotation.z=s*.33
      if(cat){
        for(const t of [-1,1]){
          ball(face,stripe,s*.383,.014+t*.055,.108,.06,.028,.094).rotation.z=s*t*.09
          line(face,'#5b3925',[[s*.21,-.08,.305],[s*.328,-.075+t*.028,.284],[s*.459,-.057+t*.062,.221]],.009)
        }
      }
    }
    const z=panda?.358:.327
    ball(eyes,'#211825',s*.157,.022,z,.047,.063,.034)
    ball(eyes,'!#fffef4',s*.157-.012,.047,z+.032,.018)
    ball(face,pink,s*.246,-.071,fox?.31:.285,.063,.032,.021).rotation.y=s*.49
    if(fox)ball(face,cream,s*.145,.125,.294,.053,.021,.027).rotation.z=-s*.31
    ball(face,cream,s*.048,-.083,.342,.092,.077,fox?.104:.067)
  }
  if(cat)for(const i of [-1,0,1]) {
    ball(face,stripe,i*.08,.21,.276,.023,.074,.024).rotation.x=-.64
    ball(face,stripe,i*.1,.11,-.33,.033,.135,.022).rotation.x=.37
  }
  const nose=fox?.44:.402
  ball(face,rabbit||cat?'#bc5362':black,0,-.047,nose,.049,.034,.026)
  line(face,'#512330',[[-.049,-.106,nose],[0,-.124,nose+.004],[.049,-.106,nose]],.01)
  const hat=g(face,0,.306,-.038)
  hat.rotation.z=-.085
  cyl(hat,'#fffdf4',0,.036,0,.249,.166,.222)
  cyl(hat,coat,0,.015,0,.248,.08,.239)
  for(let i=0;i<6;i++){
    let a=i*Math.PI/3
    ball(hat,'#fffdf7',.166*Math.cos(a),.178,.142*Math.sin(a),.141,.135,.141)
  }
  ball(hat,'#fffef6',0,.212,0,.187,.15,.161)
  for(const s of [-1,1]){
    const pin=g(hat,0,.042,s*.281)
    pin.rotation.order='YXZ';pin.rotation.y=s<0?Math.PI:0;pin.rotation.x=-.25
    label(pin,0,0,0,.195,.195,(c,w,h)=>badge(c,w,h,look),true,128).rotation.x=0
  }
  batch(face)
  const tail=g(body,0,.266,-.28)
  if(fox){
    ball(tail,fur,.02,.075,-.184,.133,.135,.262).rotation.x=.41
    ball(tail,cream,.017,.183,-.38,.104,.109,.143).rotation.x=.58
  }else if(cat){
    line(tail,fur,[[0,0,0],[.07,.07,-.192],[.164,.191,-.32],[.132,.326,-.399]],.062)
    for(const v of [[.063,.068,-.176],[.156,.19,-.316]])ball(tail,stripe,...v,.069)
    ball(tail,cream,.132,.326,-.399,.068)
  }else ball(tail,cream,0,.025,-.073,rabbit?.127:.092)
  function animate(t,run,stride,reach) {
    tail.rotation.y=Math.sin(t*5)*(fox?.42:.61)
    for(const [i,ear] of ears.entries()){
      const s=i*2-1
      ear.rotation.z=-s*((rabbit?.37:fox?.39:.27)+.045*Math.sin(t*4+i)+.066*run*Math.sin(stride))
      ear.rotation.x=rabbit?-.22-.6*run-.2*reach+.12*Math.sin(t*5+i):-.07*reach
    }
  }
  return {feet,arms,head,eyeGroup:eyes,animate}
}
