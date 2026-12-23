import {identity,makeAnimal,floorStamp} from './chefs.mjs';
import sol from './clips/sol.json'
import opus from './clips/opus.json'
import neon from './clips/neon.json'
import flash from './clips/flash.json'

const examples = {sol, opus, neon, flash}
const selected = location.hash.slice(1)
const clip = Object.hasOwn(examples, selected) ? examples[selected] : sol
for (const a of clip.actions) {
  if (a.name === 'cook') a.arguments.slot_id = a.note.match(/on (\w+:\d+)/)[1]
}
import * as T from 'three';
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import {mergeGeometries} from 'three/examples/jsm/utils/BufferGeometryUtils.js';
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)], pi=Math.PI, tau=pi*2, {sin,cos,abs,min,max,pow,sqrt}=Math;
let renderer=new T.WebGLRenderer({canvas:$('#stage'),alpha:true,antialias:true,preserveDrawingBuffer:false,powerPreference:'high-performance'});
renderer.setPixelRatio(1);renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap
let cam=new T.OrthographicCamera(-5,5,5,-5,.1,90), scene, world, fixed, hero, style=0, night, space, col, active=[],fires=[],lanterns=[],timers=[],sparks=[],stars=[],trails=[],held,head,feet,arms,eyeGroup,blade,ticketToken;
const matcache=new Map, meshcache=new Map;
function material(c){
 if(typeof c!="string")return c
 if(!matcache.has(c)){
  let spec=c.charAt(0),color=c.replace(/^[!+]/,'');
  matcache.set(c,spec=='!'?new T.MeshBasicMaterial({color}):new T.MeshStandardMaterial({color,roughness:spec=='+'?.21:.61,metalness:spec=='+'?.25:.01}))
 }
 return matcache.get(c)
}
function g(p,x=0,y=0,z=0){let o=new T.Group();o.position.set(x,y,z);p.add(o);return o}
function geometry(id,make){if(!meshcache.has(id))meshcache.set(id,make());return meshcache.get(id)}
function put(p,geo,c,x,y,z){let m=new T.Mesh(geo,material(c));m.position.set(x,y,z);p.add(m);m.castShadow=!m.material.isMeshBasicMaterial;m.receiveShadow=m.castShadow;return m}
function box(p,c,x,y,z,w,h,d,r=.04){return put(p,geometry([w,h,d,r].join('/'),()=>r?new RoundedBoxGeometry(w,h,d,2,r):new T.BoxGeometry(w,h,d)),c,x,y,z)}
function ball(p,c,x,y,z,a,b=a,d=a){let m=put(p,geometry('sphere',()=>new T.SphereGeometry(1,20,13)),c,x,y,z);m.scale.set(a,b,d);return m}
function cyl(p,c,x,y,z,r,h,rb=r,n=32){return put(p,geometry('cy'+[r,h,rb,n].join('/'),()=>new T.CylinderGeometry(r,rb,h,n)),c,x,y,z)}
function ring(p,c,x,y,z,r,d=.02){let m=put(p,geometry('ring'+[r,d].join('/'),()=>new T.TorusGeometry(r,d,8,40)),c,x,y,z);m.rotation.x=pi/2;return m}
function line(p,c,pts,r=.015){let vs=pts.map(v=>new T.Vector3(...v));return put(p,new T.TubeGeometry(new T.CatmullRomCurve3(vs),14,r,7,false),c,0,0,0)}
function label(p,x,y,z,w,d,paint,lit=true,sz=512){
 let e=document.createElement('canvas');e.width=sz;e.height=sz*d/w;paint(e.getContext('2d'),e.width,e.height)
 let map=new T.CanvasTexture(e);map.colorSpace=T.SRGBColorSpace;map.anisotropy=8;
 const m=put(p,new T.PlaneGeometry(w,d),new (lit?T.MeshBasicMaterial:T.MeshStandardMaterial)({map,transparent:true,depthWrite:false}),x,y,z);
 m.rotation.x=-pi/2;m.castShadow=false;return m
}
function light(x,y,z,color,i,d){let l=new T.PointLight(color,i,d,1.8);l.position.set(x,y,z);world.add(l);return l}
function lighting(s,bright=false){
 let sun=new T.DirectionalLight(bright?'#fff5e4':night?'#ffbf8e':space?'#c2dfff':'#fff0cc',bright?2.2:night?1.65:space?2.05:2.4);
 sun.position.set(-4,9,-3.5);s.add(sun);sun.castShadow=!bright
 Object.assign(sun.shadow.camera,{left:-7,right:7,top:7,bottom:-7,near:.1,far:30});
 sun.shadow.normalBias=.008;sun.shadow.bias=-.00017;sun.shadow.mapSize.set(2048,2048);sun.shadow.radius=3;
 let sky=new T.HemisphereLight(bright?'#ffffff':night?'#c1c5ff':'#fffcf8',bright?'#f2c5ae':night?'#dda6ad':space?'#809aff':'#efb886',bright?2.1:night?1.5:1.83);s.add(sky)
 let fill=new T.DirectionalLight(night?'#9daeff':'#fff9ed',night?.58:.75);fill.position.set(2,4,6);s.add(fill)
}
function batch(parent){
 parent.updateWorldMatrix(true,true);let inv=parent.matrixWorld.clone().invert(),rows=new Map()
 parent.traverse(m=>{
  if(!m.isMesh||m.material.map||m.material.transparent||m.userData.noBatch)return;
  let k=m.material.isMeshBasicMaterial?'flat':m.material.metalness>.1?'steel':'normal';
  if(!rows.has(k))rows.set(k,[])
  rows.get(k).push(m)
 })
 for(let [k,ms] of rows){
  let parts=ms.map(m=>{
   let geo=m.geometry.index?m.geometry.toNonIndexed():m.geometry.clone()
   geo.applyMatrix4(new T.Matrix4().multiplyMatrices(inv,m.matrixWorld));
   let n=geo.attributes.position.count,colors=new Float32Array(n*3)
   for(let i=0;i<n;i++)m.material.color.toArray(colors,3*i)
   geo.setAttribute('color',new T.BufferAttribute(colors,3));m.removeFromParent();return geo
  });
  let ma=ms[0].material.clone();ma.color.set(0xffffff);ma.vertexColors=true
  let fused=put(parent,mergeGeometries(parts),ma,0,0,0);fused.userData.noBatch=true;parts.forEach(x=>x.dispose())
 }
}
const textureCache={};
function shade(p,x,y,z,w,d,opacity=.4,color='#421b10',glow=false){
 let key=color+glow;if(!textureCache[key]){
 let e=document.createElement('canvas');e.width=e.height=128;
 let ctx=e.getContext('2d'), grad=ctx.createRadialGradient(64,64,0,64,64,64);
 grad.addColorStop(0,color);grad.addColorStop(.46,color+'80');grad.addColorStop(1,color+'00');ctx.fillStyle=grad;ctx.fillRect(0,0,128,128);
 let map=new T.CanvasTexture(e);map.colorSpace=T.SRGBColorSpace;textureCache[key]=map
 }
 let mesh=put(p,geometry('plane',()=>new T.PlaneGeometry(1,1)),new T.MeshBasicMaterial({map:textureCache[key],transparent:true,opacity,depthWrite:false,blending:glow?T.AdditiveBlending:T.NormalBlending}),x,y,z)
 mesh.rotation.x=-pi/2;mesh.scale.set(w,d,1);return mesh
}
function txt(ctx,s,x,y,size,c,font='Avenir Next',weight=800){ctx.fillStyle=c;ctx.textAlign='center';ctx.textBaseline='middle';ctx.font=weight+' '+size+'px "'+font+'", sans-serif';ctx.fillText(s,x,y)}
function plate(p,x,y,z,r){
 cyl(p,'#ddc6b7',x,y,z,r,.055,r*.83)
 ring(p,'#fff6e8',x,y+.032,z,r*.92,r*.095);cyl(p,'#fff9ed',x,y+.032,z,r*.89,.02)
 ring(p,'#739ba8',x,y+.047,z,r*.78,.009)
}
function food(p,k,x,y,z,sc=1,ang=0){
 let a=g(p,x,y,z);a.scale.setScalar(sc);a.rotation.y=ang;
 if(k=='tomato'){
  ball(a,'#e53417',0,0,0,.265,.216,.24)
  for(let i=0;i<5;i++){let t=i*tau/5;ball(a,'#3e8832',.082*cos(t),.204,.082*sin(t),.103,.021,.035).rotation.y=-t}
  cyl(a,'#408722',0,.243,0,.018,.08);
 }else if(k=='lettuce'){
  ball(a,'#b2d853',0,.02,0,.24,.19,.24)
  for(let i=0;i<9;i++){let q=g(a);q.rotation.y=i*2.39;let rad=i<5?.187:.098;ball(q,i%3?i<5?'#62ab32':'#a5d645':'#86be28',rad,i<5?0:.115,0,.09,.196,.151).rotation.z=i<5?-.58:-.24}
  ball(a,'#bade50',0,.176,0,.128,.099,.129)
 }else if(k=='egg'){
  ball(a,'#fff1d3',0,0,0,.18,.2,.26)
 }else if(k=='fried'){
  ball(a,'#fff8e5',0,0,0,.271,.04,.242);ball(a,'#ffb008',0,.046,0,.124,.087,.12);
 }else if(k=='bun'){
  cyl(a,'#e9a042',0,-.026,0,.275,.12)
  ball(a,'#f1a23c',0,.035,0,.287,.184,.285)
  for(let i=0;i<11;i++) {let r=.19*sqrt(i/11),t=i*2.39;ball(a,'#fff3b9',cos(t)*r,.223-r*r*1.39,sin(t)*r,.012,.009,.029).rotation.y=t}
 }else if(k=='cheese'){
  for(let i=0;i<3;i++)box(a,i%2?'#ffb913':'#ffd047',0,-.06+i*.08,0,.48,.092,.42,.03).rotation.y=i*.12
  for(let [x,z] of [[-.108,.123],[.1,-.05],[-.092,-.067]])cyl(a,'#ef9218',x,.147,z,.042,.008)
 }else if(k=='carrot'){
  cyl(a,'#ff7525',-.055,0,0,.145,.46,.027).rotation.z=-pi/2
  for(let i=-1;i<=1;i++)ball(a,'#43992f',.229,0,i*.065,.145,.053,.047).rotation.y=-i*.48
 }else if(k=='beef'||k=='patty'){
  let done=k=='patty';
  box(a,done?'#914021':'#ffb9a1',0,0,0,.53,.172,.435,.085)
  box(a,done?'#9f4823':'#d53622',0,.078,0,.467,.057,.374,.028)
  if(done)for(let i=-1;i<=1;i++)box(a,'#502618',i*.11,.109,0,.033,.015,.305,.006).rotation.y=.4
  else{line(a,'#ffddc0',[[-.19,.11,.085],[-.07,.11,.04],[.01,.11,-.07],[.161,.11,-.14]],.023);ball(a,'#fff7cf',.09,.11,.06,.056,.015,.059)}
 }else if(k=='chicken'){
  let q=g(a);q.rotation.y=.37;ball(q,'#ed915b',-.07,0,0,.223,.177,.192)
  cyl(q,'#fff2d9',.155,0,0,.05,.26).rotation.z=pi/2
  for(let z of [-.048,.048])ball(q,'#fff2d9',.281,0,z,.064)
 }else if(k=='mushroom'){
  cyl(a,'#fff2d7',0,-.077,0,.104,.253,.139);ball(a,'#a85831',0,.052,0,.238,.155,.241)
  for(let i=0;i<4;i++)ball(a,'#fdd5ab',cos(i*1.57)*.06,.199,sin(i*1.57)*.06,.059,.012,.024).rotation.y=-i*1.57
 }else if(k=='potato'){
  ball(a,'#dea146',0,0,0,.272,.202,.188)
  for(let [x,z] of [[-.174,.032],[.071,-.082],[.177,.033]])ball(a,'#a86b2e',x,.203-1.6*x*x-3*z*z,z,.02,.012,.019)
 }else if(k=='broth'){
  cyl(a,'#e96526',0,-.04,0,.198,.29,.156);ring(a,'#ffe0aa',0,.105,0,.189,.023)
  cyl(a,'#aa3711',0,.106,0,.174,.01)
  for(let i=0;i<4;i++)ball(a,'#ffba32',cos(i*2.4)*.099,.115,sin(i*2.4)*.099,.035,.01,.027)
 }else if(k=='noodles'){
  box(a,'#ffc252',0,0,0,.51,.154,.37,.061)
  for(let v=-2;v<=2;v++)line(a,'#ffe482',Array.from({length:9},(_,i)=>[-.225+i*.056,.092,.059*v+.022*sin(v+i*2.25)]),.028)
  box(a,'#da4b2f',0,.058,0,.114,.153,.393,.032)
 }else if(k=='burger'){
  plate(a,0,-.19,0,.37)
  cyl(a,'#e99c43',0,-.09,0,.272,.095);cyl(a,'#70311d',0,0,0,.274,.107);
  cyl(a,'#eb3a0c',0,.062,0,.269,.047)
  for(let i=0;i<8;i++)ball(a,'#79be38',.232*cos(i*.785),.109,.232*sin(i*.785),.102,.052,.089);
  food(a,'bun',0,.2,0)
 }else if(k=='ramen'){
  cyl(a,'#f8f2e3',0,-.07,0,.367,.278,.176);ring(a,'#c33123',0,.04,0,.348,.024)
  cyl(a,'#cc651f',0,.06,0,.331,.02);for(let i=0;i<4;i++)ring(a,'#ffcd66',0,.08,0,.08+i*.057,.023);
  food(a,'fried',.077,.13,-.045,.76)
  for(let i=0;i<6;i++)cyl(a,'#469a4a',-.149+.087*cos(i),.13,.133+.087*sin(i),.029,.04)
 }
 return a
}
function herb(p,x,y,z,s=1,pot=true){
 let a=g(p,x,y,z);a.scale.setScalar(s)
 if(pot){cyl(a,space?'#f8f1ff':night?'#2d5e62':'#bc5030',0,.175,0,.263,.35,.195);ring(a,space?'#8cb0dd':night?'#213e49':'#df6739',0,.343,0,.262,.032);cyl(a,'#4a3022',0,.341,0,.244,.023)}
 let stem=g(a,0,pot?.32:0,0);
 for(let i=0;i<13;i++){let b=g(stem);b.rotation.y=i*2.39;let c=space?['#7f62f5','#53dbc4','#9c9cff']:['#377538','#519535','#7aaf41'];let leaf=ball(b,c[i%3],i<8?.179:.084,.19+(i%4)*.052,0,.123,.28,.091);leaf.rotation.z=-(i<8?.86:.37);leaf.rotation.x=.23}
}
function table(root,x,z,red){
 let s=g(root,x,0,z);s.rotation.y=(x<0?1:-1)*.23;
 shade(s,0,.012,0,2.5,2.4,.6)
 cyl(s,'#572c21',0,.3,0,.22,.56,.36)
 cyl(s,'#7f4324',0,.585,0,.825,.14)
 cyl(s,red?'#bd4731':'#2f8377',0,.637,0,.834,.116)
 ring(s,red?'#ef9472':'#80bfa5',0,.7,0,.755,.013)
 for(let i=-1;i<=1;i+=2){
  plate(s,0,.733,i*.47,.208)
  cyl(s,'#f8d6a1',.33*i,.804,i*.375,.076,.19,.064)
  cyl(s,'#954021',.33*i,.902,i*.375,.063,.01)
  let c=g(s,0,0,i*1.17)
  for(let a of [-1,1])for(let b of [-1,1])cyl(c,'#66321f',a*.2,.2,b*.2,.042,.4)
  box(c,'#82462c',0,.33,0,.72,.13,.625,.071);box(c,red?'#e8af49':'#af4a32',0,.418,0,.651,.136,.58,.08)
  box(c,'#874329',0,.639,i*.26,.697,.49,.115,.052)
 }
 herb(s,0,.697,0,.44)
}
function lantern(p,x,y,z,r=1){
 let a=g(p,x,y,z);a.scale.setScalar(r)
 cyl(a,'#311924',0,.41,0,.025,.5);
 ball(a,'!#ff5727',0,0,0,.246,.36,.244)
 for(let i=-4;i<=4;i++)ring(a,i==4||i==-4?'#431722':'#c3381d',0,.076*i,0,.247*sqrt(1-pow(i/4.9,2)),i==4||i==-4?.044:.009)
 cyl(a,'#2c1a28',0,.333,0,.139,.081);cyl(a,'#2c1a28',0,-.343,0,.139,.081)
 cyl(a,'!#ffa83f',0,-.466,0,.056,.194,.078)
 shade(a,0,.18,0,1.71,1.71,.32,'#fb5711',true);lanterns.push(a)
}
function exterior(){
 const p=fixed;
 if(!space){
 box(p,night?'#15132b':'#bd7642',0,-.35,0,30,.55,25)
 for(let i=-6;i<=6;i++)for(let j=-5;j<=5;j++){
  if(abs(i)<3&&abs(j)<3)continue
  let x=i*1.42,z=j*1.42;
  box(p,night?['#252137','#1b1c30','#2f243f'][abs(2*i+j)%3]:['#bf7040','#cd8050','#d28855'][abs(i*3+j)%3],x,-.045,z,1.408,.08,1.407,.01)
 }
 for(let sign of [-1,1]){
  if(night){
   for(let i=0;i<12;i++){
    let z=-5+i*.9;box(p,'#43212a',sign*5.42,.195,z,2.48,.382,.885,.038)
    box(p,'#6d3125',sign*5.42,.435,z,2.48,.122,.871,.018)
    box(p,'#bd422c',sign*4.87,.64,z,.627,.26,.726,.075)
    if(i%3==0){herb(p,sign*5.1,.51,z,.8);lantern(p,sign*4.36,1.04,z,1.07)}
    else plate(p,sign*5.53,.53,z,.26)
   }
   box(p,'#211625',sign*4.04,.175,0,.168,.72,9)
   for(let i=-8;i<=8;i++)box(p,'#994b29',sign*4.03,.541,.48*i,.106,.036,.457,.01)
  }else{
   for(let i=-1;i<=1;i+=2)table(p,sign*5.38,i*1.947,sign*i>0)
   herb(p,sign*4.54,0,0,1.39);herb(p,sign*4.64,0,sign*.47,.69)
   box(p,'#834631',sign*3.76,.307,0,.25,.796,7.6)
   for(let i=-3;i<=3;i++)box(p,'#a7532b',sign*3.755,.752,1.071*i,.331,.129,1.061,.022)
  }
 }
 if(!night){
  box(p,'#eed7a7',0,.02,-4.98,20,.09,2.22)
  for(let i=-10;i<=10;i++)box(p,i%2?'#e45334':'#fff3d0',i*.49,.604,-4.59,.492,.2,1.2,.07).rotation.x=.17;
  for(let i=-8;i<=8;i++){
   herb(p,i*.92,.02,4.38,.98)
   for(let j=-1;j<=1;j++){
    let f=g(p,i*.92+j*.18,.85+.06*sin(i*6+j),4.38+.15*cos(i+j));f.rotation.x=.45
    for(let k=0;k<5;k++)ball(f,['#fff7cd','#ff875c','#ffc03d'][j+1],.075*cos(k*tau/5),0,.075*sin(k*tau/5),.06,.05,.06)
    ball(f,'#ffa62f',0,.034,0,.052)
   }
  }
 }else{
  for(let j=0;j<5;j++)box(p,j%2?'#231624':'#35212d',0,.478-j*.07,-4.2-j*.29,16,.22,.4)
  for(let j=-8;j<=8;j++){box(p,'#773023',j*.54,.118,4.374,.526,.224,1.19);if(j%3==1)lantern(p,j*.54,.75,4.58,.87)}
 }
 }else{
 // Stepped arcades and isolated garden spires on the floating island.
 for(let i=-3;i<=3;i++){
  for(let side of [1,-1]){
   let rail=g(p,0,0,0);rail.rotation.y=side==1?0:pi/2;
   box(rail,'#f9907b',1.04*i,-.924,3.234,.271,1.65,.45,.04)
   box(rail,'#be5865',1.04*i,-1.728,3.235,.38,.16,.488,.028)
   for(let a of [-1,1])for(let k=0;k<4;k++)box(rail,'#f88b73',1.04*i+a*(.16+k*.048),-.38-k*.092,3.229,.342-k*.077,.143,.418,.009)
  }
 }
 box(p,'#f68778',0,-1.89,0,6.99,.32,6.99,.12)
 box(p,'#fdc286',0,-2.02,0,6.74,.17,6.74,.06);
 for(let [x,z,h] of [[-5.7,1.4,1.3],[1,-5.67,.8],[-5,-3.4,1],[6,0,.33],[-.8,6,.65],[-3,5,.32],[3,-5,.25]]){
  let a=g(p,x,h-2,z);box(a,'#84cecc',0,-3,0,1.23,6,1.23,.029);box(a,'#fff3ce',0,0,0,1.37,.163,1.37,.04);
  for(let j of [-1,1]){cyl(a,j==1?'#fa7764':'#feb078',j*.2,.425,-j*.139,.015,j==1?1.37:.93,.348,8);ball(a,'#fff0aa',j*.2,j==1?1.103:.89,-j*.139,.051)}
 }
 for(let j=0;j<13;j++){let a=g(p,4.16+j*.28,-1.84-j*.138,-1.21);box(a,'#ffe4ab',0,0,0,.282,.29,1.05,.012)}
 for(let i=0;i<19;i++){
  let a=g(world,7.56*cos(i*2.4),-3.9-(i%6)*1.45,8.3*sin(i*2.4))
  for(let j=-2;j<=2;j++)ball(a,'!#fae0d6',j*.86,.17*sin(i+j),0,1.14,.36+.3*cos(i*j),.8)
  stars.push([a,a.position.x])
 }
 }
}
const look=identity(clip)
function floorPattern(ctx,w,h){floorStamp(ctx,w,h,look)}
function makeRoom(){
 exterior();
 let p=fixed;
 box(p,col.edge,0,-.215,0,7.4,.38,7.38,space?.18:.11)
 box(p,col.dark,0,-.326,0,7.21,.209,7.23,.08)
 let n=space?5:night?10:15,sz=5/n;
 for(let i=0;i<n;i++)for(let j=0;j<n;j++){
  let color=col.tiles[(i+j)%2]
  box(p,color,(i+.5)*sz-2.5,-.032,(j+.5)*sz-2.5,sz-.006,.068,sz-.006,.008)
 }
 label(p,0,.012,0,4.97,4.97,floorPattern,true,1024)
 for(let side of [-1,1]){
  shade(p,side*2.48,.018,0,.75,7,.36,'#1d0913');shade(p,0,.018,side*2.48,7,.73,.36,'#1d0913')
 }
 for(let x=-3;x<=3;x++)for(let z=-3;z<=3;z++)if(max(abs(x),abs(z))==3){
  let bottom=night?'#592723':space?'#589eab':'#46877a';
  box(p,bottom,x,.236,z,.998,.531,.998,.033)
  box(p,col.dark,x,.476,z,1.004,.092,1.006,.026)
  box(p,col.top,x,.561,z,.999,.151,1,.052)
  if(z==3||space){
   box(p,col.edge,x,.26,z+.494,.82,.31,.047,.02)
   box(p,space?'#ffe3a2':'+#fdd488',x,.332,z+.535,.24,.048,.048,.017)
   if(space)box(p,'#fff1c7',x+.49,.257,z,.053,.32,.78)
  }
 }
 if(!space){
  box(p,col.dark,0,.513,-3.695,7.606,1.43,.281,.02)
  for(let j=0;j<3;j++)for(let i=-6;i<=6;i++)box(p,night?['#57262a','#672f29','#823729'][abs(i+j)%3]:['#df9460','#ea9e6f','#eca474'][abs(i+j)%3],i*.58,.805+j*.157,-3.534,.568,.15,.081,.01)
  box(p,night?'#4a1d1e':'#95532e',0,1.29,-3.654,7.75,.146,.4,.045)
  if(night){
   for(let i=-3;i<=3;i++){
    box(p,'#9f321f',i*.88,1.179,-3.554,.84,.578,.11,.015)
    box(p,'#e98a35',i*.88,1.412,-3.54,.838,.042,.12,.01)
    label(p,i*.88,1.217,-3.486,.52,.4,(ctx,w,h)=>txt(ctx,['ら','ー','め','ん','食','堂','✦'][i+3],w/2,h/2,h*.87,'#ffedbb','Hiragino Sans')).rotation.x=-.35
   }
   for(let x of [-3.1,3.1]){lantern(p,x,1.318,-3.17,1.28);light(x,1.58,-2.7,'#ff6329',2.12,4)}
   for(let x of [-3.2,3.2]){lantern(p,x,.977,3.21,.92);light(x,1.25,2.84,'#ff8931',1.54,3.6)}
  }else{
   for(let i of [-2.17,0,2.17]){
    box(p,'#19655b',i,1.043,-3.507,1.517,.538,.15,.038)
    box(p,'#a9e3d7',i,1.04,-3.43,1.387,.427,.04,.02)
    for(let j of [-1,1])box(p,'#ffefa9',i+j*.23,1.04,-3.4,.038,.44,.04)
    box(p,'#fff2c6',i,.765,-3.404,1.58,.112,.212,.03)
   }
  }
 }
 for(let sign of [1,-1]){
  if(!night){herb(p,sign*3,.64,-3,1.03);herb(p,sign*3,.64,3,.81)}
  for(let j=0;j<2;j++){
   let x=sign*(2.685+.303*j)
   cyl(p,j?'#fc7740':'#e1b955',x,.824,2.817,.122,.327,.125)
   cyl(p,'#fff4d5',x,1.028,2.817,.04,.111,.107)
  }
 }
}
const binList=['beef','chicken','mushroom','carrot','tomato','egg','noodles','broth','potato','cheese','bun','lettuce']
function prep(){
 let p=fixed;
 binList.forEach((key,i)=>{
  let a=g(p,i>=10?i-9:i<5?-3:3,.64,i>=10?3:i%5-2)
  let rim=space?'#ffbd81':night?'#bb6b34':'#edba6d';
  box(a,col.dark,0,.026,0,.904,.083,.901,.066)
  box(a,night?'#7d4327':space?'#d98479':'#ba7040',0,.096,0,.827,.091,.827,.044)
  for(let j of [1,-1]){
   box(a,rim,j*.402,.169,0,.076,.197,.864,.023)
   box(a,rim,0,.166,j*.408,.82,.188,.068,.022)
  }
  let count=['egg','tomato','mushroom','potato','bun'].includes(key)?3:['lettuce','noodles','cheese','broth'].includes(key)?1:2
  if(count==3){for(let j=0;j<3;j++){let a0=j*tau/3+.62;food(a,key,.199*cos(a0),.244,.195*sin(a0),key=='egg'?.81:.7,a0+.76)}}
  else if(count==2){for(let j of [1,-1])food(a,key,0,.235,j*.161,.912,key=='carrot'?j*3.14/2+.28:.175)}
  else food(a,key,0,.26,0,1.29,.108)
  if(space)box(a,'!#ffeccd',0,.205,.455,.39,.045,.021,.009)
 })
 // cook range
 for(let j=0;j<4;j++){
  let a=g(p,j-2,.65,-3);
  box(a,'+#526067',0,.064,0,.952,.158,.919,.082)
  box(a,'#252133',0,.137,0,.804,.059,.803,.04)
  for(let i of [-1,1])cyl(a,i==1?'#f24416':'#a9b7b6',i*.25,.05,.481,.053,.084).rotation.x=pi/2
  ring(a,'#544340',0,.205,0,.33,.04)
  ring(a,'#372934',0,.215,0,.291,.021)
  let height=j==1?.45:.306
  if(j==3){
   box(a,'#473337',0,.246,0,.763,.11,.64,.024)
   for(let b=-3;b<=3;b++)box(a,'+#716069',b*.092,.312,0,.034,.05,.634,.02)
  }else if(j==2){
   box(a,'#415066',0,.383,0,.808,.441,.732,.059)
   box(a,'#ff8742',0,.351,.373,.647,.247,.024,.01)
   box(a,'#3b2320',0,.35,.396,.579,.186,.021)
   for(let w=-1;w<=1;w++)ball(a,'!#ff8c39',w*.161,.328,.413,.067,.035,.011)
   box(a,'+#ebd8b3',0,.547,.393,.425,.045,.097)
   box(a,'#2f2535',0,.591,0,.682,.034,.587)
   for(let i=-2;i<=2;i++)box(a,'#726170',i*.099,.615,0,.041,.026,.4)
  }else{
   let r=.349,top=j==1?.485:.338;
   cyl(a,j==1?'+#cf482b':'+#282432',0,(top+.213)/2,0,r,top-.213,.282)
   ring(a,j==1?'+#f7ce8c':'+#575265',0,top,0,r,.023)
   cyl(a,'#332734',0,top+.001,0,r*.9,.012)
   if(j==1)for(let s of [1,-1])box(a,'#382231',s*.391,.377,0,.173,.075,.179)
   else {let hand=g(a);hand.rotation.y=-.64;box(hand,'#271d26',0,.288,.459,.128,.091,.413,.043)}
  }
 }
 // knife and board
 let board=g(p,2,.635,-3)
 box(board,'#ae5724',0,.07,0,.846,.14,.79,.061)
 box(board,'#edb768',0,.145,0,.83,.035,.774,.02)
 for(let i=-2;i<=2;i++)box(board,'#d69356',i*.144,.161,0,.01,.008,.723)
 blade=g(world,2.13,.854,-3);blade.rotation.y=.34
 box(blade,'+#dde4e1',0,0,-.141,.158,.071,.42,.021)
 box(blade,'#523121',-.045,0,.25,.081,.086,.428)
 for(let s of [-1,1])cyl(blade,'#fff2ca',-.045,.044,.176+s*.06,.014,.005)
 for(let i=0;i<4;i++)plate(p,-2,.676+i*.072,3,.384)
 // pass
 box(p,col.dark,-1,.699,3,.888,.129,.787,.078)
 box(p,'#e7c597',-1,.767,3,.788,.035,.654,.025)
 for(let i=-2;i<=2;i++)box(p,'#be976d',-1+i*.146,.786,3,.02,.014,.636)
 cyl(p,'#493026',-.741,.818,3.249,.136,.051)
 ball(p,'+#fdb628',-.741,.85,3.249,.124,.114,.124)
 ball(p,'#714321',-.741,.977,3.249,.039)
 box(p,night?'#b42c25':space?'#f58965':'#b9391b',-1,.289,3.557,.864,.326,.071,.028)
 label(p,-1,.339,3.653,.771,.265,(c,w,h)=>txt(c,'SERVE',w/2,h*.52,h*.702,'#fff1d8')).rotation.x=-.904
 cyl(p,'#4d7975',0,.708,3,.371,.142,.338)
 ring(p,'+#a9ccc4',0,.783,3,.345,.03)
 cyl(p,'#17222c',0,.79,3,.307,.02)
}
function makeChef(){
 let a=hero=g(scene),b=g(a);hero.body=b;hero.scale.setScalar(1.145)
 const animal=makeAnimal(b,look,{g,ball,box,cyl,ring,line,label,batch})
 ;({feet,arms,head,eyeGroup}=animal)
 hero.animate=animal.animate
 held=g(b,0,.559,.483)
 for(let k of [...binList,'fried','patty',...Object.keys(clip.menu)]){
   let m=g(held);m.name=k;if(clip.menu[k])platter(m,k);else food(m,k,0,0,0,.77);batch(m)
 }
 hero.sha=shade(scene,0,.033,0,1.115,.83,.62,'#250918')
 hero.halo=ring(scene,night?'!#ffdf77':space?'!#ff6b51':'!#fff1b4',0,.039,0,.431,.016)
 hero.dst=ring(world,'!#fff3a9',0,.98,0,.478,.022)
 for(let i=0;i<14;i++)trails.push(ball(world,new T.MeshBasicMaterial({color:night?'#ffc87c':space?'#ffffef':'#ffffff',transparent:true,depthWrite:false}),0,.035,0,.025))
 for(let i=0;i<30;i++)sparks.push(box(world,['!#fdc846','!#ff5c51','!#4ace9a','!#fcf9e2'][i%4],0,0,0,.047,.09,.029,.002))
}

function fit(){
 const w=960,h=756,b={left:0,top:0,width:w,height:h}
 renderer.setSize(w,h,false)
 const theta=.952
 world.scale.x=stretch=clamp(b.width/(b.height*1.62),1,1.19)
 const scale=min(b.width/(8.05*stretch),b.height/7.02)
 cam=new T.PerspectiveCamera(360/pi*Math.atan(h/(2*scale*20)),w/h,.1,90)
 cam.position.set(0,.36+20*sin(theta),20*cos(theta))
 cam.lookAt(0,.36,0);cam.setViewOffset(w,h,Math.round(w/2-b.left-b.width/2),Math.round(h/2-b.top-b.height/2),w,h)
 cam.updateProjectionMatrix();cam.updateMatrixWorld();world.updateMatrixWorld()
}
function platter(p,id){
 plate(p,0,0,0,.434)
 clip.menu[id].ingredients.forEach(({ingredient:k},i)=>food(p,k=='egg'?'fried':k=='beef'?'patty':k,i%2?.169:-.169,.122,i<2?-.156:.156,.65,-.45))
}
const clamp=(v,a=0,b=1)=>min(b,max(a,v)),ease=v=>clamp(v)**2*(3-2*clamp(v)),mix=(a,b,f)=>a+(b-a)*f
const turn=(a,b,f)=>a+Math.atan2(sin(b-a),cos(b-a))*ease(f)
let stretch=1
const stations={pan:[-2,-3,1.04],pot:[-1,-3,1.19],oven:[0,-3,1.31],grill:[1,-3,1.02]}
const actions=clip.actions.filter(a=>a.status==='done'), endTick=actions.at(-1).end_tick
const cancellations=clip.actions.filter(a=>a.status==='cancelled')
const burns=clip.events.filter(e=>e.type==='burned')
const served=actions.filter(a=>a.name==='serve')
const vessels=[],chops={},customers=[]
let last={x:0,z:0,face:0,at:0,stride:0,carrying:null}, duration
for (let a of actions){
 const {name:n,arguments:{ingredient:k,slot_id:slot}}=a
 let i=binList.indexOf(k), goal
 if(n==='collect')goal=i>=10?[i-9,3,1.02]:[i<5?-3:3,i%5-2,1.02]
 if(slot)goal=stations[slot.split(':')[0]]
 if(n==='chop')goal=[2,-3,.84]
 if(n==='plate')goal=[-2,3,.98]
 if(n==='serve')goal=[-1,3,.8]
 const [gx,gz]=goal||[0,0]
 let x=clamp(gx,-1.946,1.946),z=clamp(gz,-1.91,1.91)
 const dx=x-last.x,dz=z-last.z,d=Math.hypot(dx*1.17,dz)
 const face=goal?Math.atan2(gx-x,gz-z):0
 let spin=.175, travel=.22+d*.172,settle=.18,work=({chop:.94,serve:.69,plate:.92,wait:a.arguments.seconds===777?16:a.arguments.seconds===40?3.65:4.45})[n]||.496
 let start=last.at,arrive=start+spin+travel,act=arrive+settle,end=act+work
 let carrying=last.carrying
 if(n==='collect'||n==='chop')carrying=k
 if(n==='collect_cooked')carrying=k==='egg'?'fried':k
 if(n==='plate')carrying='dish'
 if(n==='cook'||n==='serve')carrying=null
 Object.assign(a,{n,k,slot,goal,x,z,dx,dz,d,start,spin,travel,arrive,face,act,work,end,from:last,carrying})
 last={x,z,face,at:end,stride:last.stride+d*4.9,carrying}
}
duration=last.at+1.85
function timeAtTick(tick){
 const a=actions.find(a=>tick<=a.end_tick)
 return mix(a.start,a.end,(tick-a.start_tick)/(a.end_tick-a.start_tick))
}
const burnTime=burns.length?timeAtTick(burns[0].tick):1e7
const fireX=burns.length?stations[burns[0].slot_id.split(':')[0]][0]:0
function pose(t){
 let a=actions.find(a=>t<a.end)||actions.at(-1)
 let {start,spin,travel,arrive,act,work,dx,dz,from,face}=a
 let phase=clamp((t-start-spin)/travel)
 // Ease through the first and last 20% of a stride, with a steady run in between.
 let f=phase<.2?3.125*phase*phase:phase>.8?1-3.125*(1-phase)**2:(phase-.1)/.8
 let run=a.d?clamp(min(phase,1-phase)*5):0
 let yaw=Math.atan2(dx*stretch,dz)
 let rot=t<arrive?turn(from.face,yaw,(t-start)/spin):turn(yaw,face,(t-arrive)/(act-arrive))
 if(!a.d)rot=turn(from.face,face,(t-start)/(act-start))
 let u=clamp((t-act)/work),stride=from.stride+f*a.d*4.9
 let tick=mix(a.start_tick,a.end_tick,clamp((t-start)/(a.end-start)))
 return {a,x:from.x+dx*f,z:from.z+dz*f,rot,u,run,stride,tick}
}
let boardFood,crumbs=[],flames=[],spatters=[],soot=[],pop,stoveLight
function setup(){
 scene=new T.Scene();world=g(scene);fixed=g(world);col={tiles:['#ffecb9','#f7cf92'],top:'#63b9a4',dark:'#824a2e',edge:'#c87439'}
 lighting(scene);makeRoom();prep();batch(fixed);makeChef();fit()
 for(let side of [-1,1])for(let j of [-1,1]){
  let q=g(world,5.38*side,0,1.947*j);q.rotation.y=-side*.23
  let m=g(q,0,0,j*1.17);m.rotation.y=j>0?pi:0
  let hair=side==j?'#b56433':side==1?'#efb974':'#67646b'
  ball(m,side==1?'#f79739':'#4c9e91',0,.67,0,.3,.32,.277)
  let h=g(m,0,1,0);ball(h,hair,0,0,0,.354,.32,.33)
  for(let e of [-1,1]){
    ball(h,hair,.239*e,.239,0,.129,.134,.085);ball(h,'#f4a57c',.239*e,.239,.05,.089,.093,.052)
    ball(h,'#291b23',e*.124,.025,.301,.029,.046,.033)
    ball(m,hair,.254*e,.75,.243,.083,.088,.144)
  }
  ball(h,'#ffe3b2',0,-.071,.314,.106,.077,.047);ball(h,'#483029',0,-.042,.36,.041,.032,.016)
  customers.push(h)
 }
 boardFood=g(world,2,.85,-2.91)
 for(let a of actions.filter(a=>a.n==='chop')){
  if(chops[a.k])continue;let r=g(boardFood),raw=food(r,a.k,0,.082,0,.81),bits=g(r)
  for(let i=0;i<5;i++)box(bits,{chicken:'#faab69',potato:'#ffcf6d',tomato:'#ff4524'}[a.k]||'#feb548',(i-2)*.09,.024,.033*sin(i*7),.078,.119,.24-.016*i,.023).rotation.y=.16*sin(i*3)
  chops[a.k]={r,raw,bits}
 }
 for(let i=0;i<11;i++)crumbs.push(box(world,i%3?'!#ffcd45':'!#fff3b0',0,0,0,.046,.086,.039,.012))
 for(let a of actions.filter(a=>a.n==='cook')){
  let [_,ready,burn]=a.note.match(/ready@(\d+), burn@(\d+)/)
  let take=actions.find(b=>b.n==='collect_cooked'&&b.slot===a.slot&&b.start_tick>=a.end_tick)
  let [x,z,h]=a.goal,oven=a.slot.includes('oven')
  const [station,num]=a.slot.split(':'), size=clip.capacities[station]
  if(size>1){x+=(num%2-.5)*.409; if(size>2)z+=(Math.floor(num/2)-.5)*.39}
  let root=g(world,x,h,z),raw=food(root,a.k,0,.062,0,oven?.69:.91,.26)
  if(size>1)root.scale.setScalar(.64)
  let cooked=a.k==='egg'||a.k==='beef'?food(root,a.k==='egg'?'fried':'patty',0,.071,0,.99):null
  let glow=shade(world,x,h-.025,z,1.24,1.24,.46,'#ff7c12',true)
  let heat=ring(root,'!#ff7b1a',0,-.018,0,oven?.201:.327,.022)
  let smoke=Array.from({length:7},()=>ball(root,new T.MeshBasicMaterial({color:'#fffdf8',transparent:true,depthWrite:false}),0,0,0,.07))
  let sizzle=Array.from({length:8},(_,i)=>ball(root,i%2?'!#ffcf4a':'!#fff1ae',0,0,0,.024))

  vessels.push({a,ready:+ready,burn:+burn,take,x,z,h,root,raw,cooked,heat,smoke,sizzle,glow})
 }
 for(let i=0;i<12;i++){
  let m=g(world)
  ball(m,i%2?'!#ff5017':'!#ffa10e',0,.215,0,.149,.288,.15)
  cyl(m,i%2?'!#ff5017':'!#ffa10e',0,.49,0,.006,.48,.125,11)
  ball(m,'!#fff45e',0,.123,.066,.091,.219,.089)
  flames.push(m)
  soot.push(ball(world,new T.MeshBasicMaterial({color:i%2?'#40262a':'#694344',transparent:true,depthWrite:false}),0,0,0,.16))
  spatters.push(box(world,i%2?'!#ffdf49':'!#ff5e12',0,0,0,.052,.106,.05,.018))
 }
 stoveLight=light(-.2,1.9,-2.8,'#ff530b',0,3.8)
 ticketToken=g(world,-1,.916,3);for(let k in clip.menu){let m=g(ticketToken);m.name=k;platter(m,k);batch(m)}
}
function drawChef(t,p,fire){
 let {a,x,z,rot,u,run,stride}=p
 let active=u>0&&u<1, chop=a.n==='chop'&&active
 let pulse=sin(pi*u),beat=chop?abs(sin(3*pi*u)):0
 let reach=a.goal?pulse:0
 let item=u<.55?a.from.carrying:a.carrying
 if(chop)item=null
 if(a.n==='serve'&&t<a.end)item='dish'
 if(a.n==='cook'&&u>=.55)item=null
 const shock=fire>0&&fire<1.1?sin(pi*fire/1.1):0
 hero.position.set(x*stretch,.018+.06*abs(sin(stride))*run+.26*shock,z)
 hero.rotation.y=rot
 hero.body.rotation.z=-.052*sin(stride)*run+.016*sin(3*t)+.036*shock*sin(36*t)
 hero.body.rotation.x=.1*run+.079*reach-.07*shock
 hero.sha.position.set(x*stretch,.031,z);hero.halo.position.set(x*stretch,.04,z)
 head.rotation.x=-.61+.042*sin(4*t)+.43*reach-.14*beat+.18*run
 head.rotation.y=a.n==='wait'?.235*sin(3*t)*pulse:0
 head.position.y=.82+.015*sin(6*t)-.043*reach+.04*shock
 eyeGroup.scale.y=1-.93*pow(max(0,cos(t*2.49+1.7)),96)+.55*shock
 feet.forEach((a,i)=>{let step=sin(stride+i*pi);a.position.z=.03+step*.152*run;a.position.y=.104+max(0,cos(stride+i*pi))*.134*run})
 arms.forEach((b,i)=>{
   b.rotation.x=-.5*sin(stride+i*pi)*run-(item?.45:0)-.65*reach
   b.position.z=.132*(item?1:0)+reach*.26+(chop?.13:0)
   b.position.y=.41+.24*reach+(i===0?.21*beat:0)+.48*shock+(chop?.11:0)
   b.position.x=(i===0?-1:1)*(.263+.133*shock)
 })
 const handoff=a.n==='serve'?ease(u):reach
 held.position.set(0,mix(.5+.021*sin(t*6),a.goal?a.goal[2]/1.145+.11:.5,handoff),.481+.467*handoff)
 held.rotation.x=-hero.body.rotation.x
 if(a.n==='chop'&&u===1)held.position.y=.5
 if(item==='dish') item=actions.filter(q=>q.name==='plate'&&q.start<=t).at(-1)?.arguments.recipe_id;for(let h of held.children)h.visible=h.name===item
 hero.animate(t,run,stride,reach)
 hero.dst.visible=!!a.goal
 if(a.goal){
   let [gx,gz,h]=a.goal
   hero.dst.position.set(gx,h+.014,gz);hero.dst.scale.setScalar(.935+.047*sin(8*t))
 }
 trails.forEach((b,i)=>{
  let age=.052+i*.021,q=pose(t-age);b.visible=q.run>.04
  b.position.set(q.x+.054*sin(i*1.6),.065+age*.35,q.z+.059*cos(i*1.96))
  b.scale.setScalar((.063+.014*sin(4*i))*(1-i/15));b.material.opacity=q.run*.59*(1-i/15)
 })
 blade.position.set(chop?2.14-.31*u:2.19,chop?.898+beat*.294:.842,chop?-2.802:-3)
 blade.rotation.set(chop?-.42*beat:0,chop?0:.36,chop?1.57:0)
 for(let [k,b] of Object.entries(chops)){
  b.r.visible=chop&&k===a.k;b.raw.visible=u<.48;b.bits.visible=!b.raw.visible
 }
 crumbs.forEach((b,i)=>{
  let f=(u*3+.05-i*.012)%1,theta=i*2.4
  b.visible=chop&&u>.3&&f>0&&f<.63
  b.position.set(2+f*.61*cos(theta),.9+.37*sin(pi*f/.65),-2.89+f*.71*sin(theta));b.rotation.set(3*f,i,7*f);b.scale.setScalar(1-f)
 })
 customers.forEach((h,i)=>{h.rotation.y=.24*sin(i*2+1.38*t);h.position.y=1+.021*sin(2*t+i)})
}
function drawStoves(t,tick,fire){
 for(let v of vessels){
  let {a,ready,burn,take,x,z,h,root,raw,cooked,heat,smoke,sizzle,glow}=v
  let on=t>=a.act+.55*a.work&&tick<burn&&(!take||t<take.act+.55*take.work)
  root.visible=glow.visible=on
  if(!on)continue
  let r=tick>=ready,hot=r&&burn-tick<=3
  glow.material.opacity=.36+.19*sin(10*t+2*x)
  if(cooked){cooked.visible=r;raw.visible=!r}
  heat.scale.setScalar(.985+.048*sin(8*t))
  raw.position.y=.077+.025*abs(sin(9*t+x))
  const oven=a.slot.includes('oven')
  heat.material=material(hot?'!#ff4330':r?'!#8dcc35':'!#ff7b1a')
  smoke.forEach((b,i)=>{
    let f=(t*1.04+i/7)%1
    b.position.set(.103*sin(4*t+i*8)+f*.12*sin(i+3*t),.13+f*.91,.08*cos(i*4)-f*.17)
    b.material.opacity=(r?.58:.36)*sin(pi*f);b.scale.setScalar(.044+.098*f)
  })
  sizzle.forEach((b,i)=>{
   let f=(t*1.9+i*.236)%1,rad=(oven?.149:.25)+.109*f
   b.position.set(rad*cos(i*2.38),.06+.23*sin(f*pi),rad*sin(i*2.38))
   b.scale.setScalar(.033*sin(f*pi))
  })
 }
 const show=fire>=0&&fire<2.9
 stoveLight.intensity=show?(3+sin(fire*14))*sin(pi*fire/2.9):0
 flames.forEach((m,i)=>{
   let v=i*2.4,r=.034+i*.023,f=(fire*1.05+i*.183)%1,l=soot[i],s=spatters[i]
   m.visible=l.visible=s.visible=show
   if(!show)return
   let strength=clamp(fire*8)*clamp((2.86-fire)*1.24)
   m.position.set(fireX+r*cos(v),1.34,-2.93+r*sin(v))
   m.scale.set(strength,strength*(.81+.49*sin(t*16+i*11)+.6*(1-r)),strength);m.rotation.z=.27*sin(v+11*t)
   l.position.set(fireX+.74*cos(v)*f+.16*sin(t*6+i),1.68+f*.82,-2.91-.12*f)
   l.scale.setScalar(.11+.198*f);l.material.opacity=.79*sin(pi*f)*clamp(2.9-fire)
   s.position.set(fireX+cos(v)*f*.89,1.65+1.266*f,-3+.752*sin(v)*f)
   s.rotation.set(v,t*4,v+f*3);s.scale.setScalar(1.45*(1-f)*strength)
 })
}
setup()
scene.background=new T.Color(0xf4ba76)
export function draw(t){
 let p=pose(t),tick=p.tick,fire=t-burnTime
 let after=t-(served.filter(a=>a.end<=t).at(-1)?.end??1e7)
 drawChef(t,p,fire);drawStoves(t,tick,fire)
 for(let m of ticketToken.children)m.visible=m.name===actions.filter(q=>q.name==='plate'&&q.start<=t).at(-1)?.arguments.recipe_id;
 ticketToken.visible=after>=0&&after<1.3
 ticketToken.position.y=.946+.186*sin(pi*clamp(after/.63));ticketToken.scale.setScalar(1-clamp((after-.82)/.48))
 for(let [i,b] of sparks.entries()){
  b.visible=after>=0&&after<1.47
  let v=i*2.4,f=clamp(after/1.47),r=(.53+.59*(i%5)/4)*f
  b.position.set(-1+cos(v)*r,.91+sin(pi*f)*(.68+1.06*((i*7)%11)/10),2.95+sin(v)*r)
  b.rotation.set(i+after*5,v+after*10,after*2);b.scale.setScalar(1.44*(1-f*f))
 }

 renderer.render(scene,cam)
 return {a:p.a,tick,served:served.filter(a=>a.end<=t).length}
}
export {clip, duration, look}
