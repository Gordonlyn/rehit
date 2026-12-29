const T=require('three'),{OrbitControls}=require('three/addons/controls/OrbitControls.js')
const {shot,defaults,DT}=require('./engine.local.cjs')
const $=id=>document.getElementById(id),host=$('stage')
const scene=new T.Scene(),camera=new T.PerspectiveCamera(43,1,.025,160)
const renderer=new T.WebGLRenderer({antialias:true})
renderer.setPixelRatio(Math.min(2,devicePixelRatio))
host.append(renderer.domElement);scene.background=new T.Color(0x182d37)
scene.add(new T.HemisphereLight(0xe6faff,0xabc7be,2.1))
const sun=new T.DirectionalLight(0xfff5db,2);sun.position.set(-6,12,4);scene.add(sun)
const controls=new OrbitControls(camera,renderer.domElement)
controls.maxPolarAngle=Math.PI*.498;controls.minDistance=.55;controls.maxDistance=60
const V=(x,y,z)=>new T.Vector3(x,z,-y), lime=0xd4ff50,teal=0x34e5cc,white=0xe2f3f5
function mesh(geo,color,parent=scene){
 const ob=new T.Mesh(geo,new T.MeshStandardMaterial({color}))
 parent.add(ob);return ob
}
function box(p,x,y,z,color){
 const ob=mesh(new T.BoxGeometry(x,z,y),color);ob.position.copy(V(...p));return ob
}
box([11.885,0,-.09],39,21,.15,0x204f4e)
box([11.885,0,-.012],23.77,10.97,.02,0x215b91)
for(const y of [-5.485,-4.115,4.115,5.485])box([11.885,y,0],23.77,.045,.005,white)
for(const x of [0,5.485,18.285,23.77])box([x,0,0],.055,x===0||x===23.77?10.97:8.23,.005,white)
box([11.885,0,0],12.8,.045,.005,white)
for(let i=-80;i<=80;i++){
 const y=i*6.399/80,h=.914+.156*(Math.abs(i)/80)**1.15
 box([11.885,y,h/2],.009,.009,h,0x102e38)
 box([11.885,y,h],.028,.082,.038,white)
}
for(let n=1;n<=12;n++)box([11.885,0,n*.074],.009,12.8,.009,0x102e38)
for(const y of [-6.399,6.399])box([11.885,y,.54],.075,.075,1.08,white)
function sphere(r,color,parent=scene){return mesh(new T.SphereGeometry(r,24,16),color,parent)}
function rod(r,color,parent=scene){
 const cylinder=mesh(new T.CylinderGeometry(r,r,1,12),color,parent)
 return (a,b)=>{
  cylinder.position.lerpVectors(a,b,.5)
  cylinder.scale.y=a.distanceTo(b)
  cylinder.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),b.clone().sub(a).normalize())
 }
}
const ball=sphere(.033,lime);ball.material.emissive.setHex(0x728800)
const racket=new T.Group();scene.add(racket)
const hoop=mesh(new T.TorusGeometry(.145,.009,10,56),lime,racket)
hoop.rotation.y=Math.PI/2;hoop.scale.x=1.19
for(let i=-6;i<=6;i++){
 const a=i/7,b=Math.sqrt(1-a*a)
 rod(.0015,white,racket)(V(0,-b*.17,a*.145),V(0,b*.17,a*.145))
 rod(.0015,white,racket)(V(0,a*.17,-b*.145),V(0,a*.17,b*.145))
}
for(const h of [-.067,.067])rod(.008,lime,racket)(V(0,.15,h),V(0,.3,0))
rod(.018,0x253139,racket)(V(0,.29,0),V(0,.49,0))
const bones=[[0,1],[0,2],[1,3],[2,4],[3,5],[4,6],[0,7],[7,8],[7,9],[8,9],[8,10],[10,11],[9,12],[12,13],[7,14],[5,15],[6,16]]
const limbs=bones.map((_,i)=>rod(i===6?.065:.032,i===12||i===13?lime:teal))
const joints=Array.from({length:17},(_,i)=>sphere(i===14?.115:.044,white))
const state={...defaults},ref=shot(defaults)
let current=ref,t=0,playing=false,view='near',last=0
const {sample,phases}=require('./swing.cjs')
const begin=-2.4,finish=2.12
const shoes=[5,6].map(()=>sphere(1,white))
const shadow=new T.Mesh(new T.CircleGeometry(1,48),new T.MeshBasicMaterial({color:0x081926,transparent:true,opacity:.4,depthWrite:false}))
shadow.rotation.x=-Math.PI/2;shadow.scale.set(.52,.32,1);scene.add(shadow)
const chest=mesh(new T.CylinderGeometry(.175,.123,1,24),0x116c78)
const visor=mesh(new T.SphereGeometry(.116,24,12,0,Math.PI*2,0,1.15),0x122d42)
const bill=mesh(new T.SphereGeometry(1,16,8),lime)
bill.scale.set(.086,.012,.113)
function pose(time){
 const {points,centre,q}=sample(time,state)
 racket.position.copy(centre);racket.quaternion.copy(q)
 joints.forEach((ob,i)=>ob.position.copy(points[i]))
 bones.forEach(([i,j],n)=>limbs[n](points[i],points[j]))
 shadow.position.set(points[0].x,.01,points[0].z)
 chest.position.lerpVectors(points[0],points[7],.5)
 chest.scale.y=points[0].distanceTo(points[7])*.9
 chest.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),points[7].clone().sub(points[0]).normalize())
 visor.position.copy(points[14]);bill.position.copy(points[14]).add(V(.105,-.021,.052))
 shoes.forEach((ob,i)=>{
   ob.position.lerpVectors(points[5+i],points[15+i],.55)
   ob.scale.set(.145,.055,.068);ob.rotation.y=i?-.58:.27
 })
}
const paths=new T.Group();scene.add(paths)
function trace(r,base){
 const pts=r.S.slice(0,Math.ceil(r.end/DT)).map(s=>V(...s.p))
 if(r.first)pts.push(V(...r.first.p))
 const col=base?0xff993c:lime
 const mat=base?new T.LineDashedMaterial({color:col,dashSize:.20,gapSize:.12}):new T.LineBasicMaterial({color:col})
 const line=new T.Line(new T.BufferGeometry().setFromPoints(pts),mat)
 line.computeLineDistances();paths.add(line)
 if(r.first?.k==='bounce'){
  const ring=mesh(new T.TorusGeometry(base?.27:.19,.035,8,32),col,paths)
  ring.position.copy(V(r.first.p[0],0,.025));ring.rotation.x=Math.PI/2
 }
}
let tween=null;controls.addEventListener('start',()=>tween=null)
function changeView(id){
 view=id
 const [eye,target]=({body:[[2.65,-2.38,1.52],[-.29,1.25,.9]],rear:[[-4.8,1.2,1.72],[0,1.15,.93]],near:[[.94,-1.23,1.44],[0,.31,1.05]],court:[[-6,-5,4.5],[8,0,.48]],top:[[12,0,23],[12,0,0]],side:[[12,-25,6],[12,0,0]]})[id]
 const endEye=V(...eye),endTarget=V(...target)
 if(!last){camera.position.copy(endEye);controls.target.copy(endTarget);controls.update()}
 else tween={eye:camera.position.clone(),target:controls.target.clone(),endEye,endTarget,start:performance.now()}
 document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.id===id))
}
for(const b of document.querySelectorAll('nav button'))b.onclick=()=>changeView(b.id)
for(const [id,label,min,max,unit] of [['forward','向前挥速',6,18,' m/s'],['up','向上挥速',0,10,' m/s'],['tilt','拍面仰角',-6,14,'°']]){
 $('inputs').insertAdjacentHTML('beforeend','<label>'+label+'<output id="'+id+'O"></output><input type="range" id="'+id+'" min="'+min+'" max="'+max+'" step=".5"></label>')
 $(id).oninput=()=>{state[id]=+$(id).value;refresh()}
 $(id).dataset.unit=unit
}
function pause(){playing=false;$('play').textContent='播放'}
function refresh(){
 pause();t=begin;current=shot(state)
 for(const id of Object.keys(defaults)){$(id).value=state[id];$(id+'O').value=state[id]+$(id).dataset.unit}
 for(const ob of [...paths.children]){paths.remove(ob);ob.geometry.dispose();ob.material.dispose()}
 trace(ref,true);trace(current,false)
 for(const [id,r] of [['refMark',ref],['nowMark',current]]){
  $(id).style.display=r.first?.k==='bounce'?'':'none'
  $(id).setAttribute('cx',r.first?.p[0]||0)
 }
 $('time').max=finish
 const a=current.setup,b=current.first
 $('result').textContent=current.status+(b?.k==='bounce'?'　'+b.p[0].toFixed(2)+' m':'')
 $('compare').textContent=b?.k==='bounce'?'相对默认纵深 '+(b.p[0]-ref.first.p[0]>=0?'+':'')+(b.p[0]-ref.first.p[0]).toFixed(2)+' m':'纵深从近端底线起算'
 $('stats').innerHTML=[['离拍速度',a.speed.toFixed(1)+' m/s'],['出球仰角',a.elev.toFixed(1)+'°'],[a.spin>=0?'上旋':'下旋',Math.round(Math.abs(a.spin))+' rpm']].map(([k,v])=>'<div class="row">'+k+'<b>'+v+'</b></div>').join('')
}
$('preset').onclick=()=>{state.tilt=Math.min(14,state.tilt+3);refresh();changeView('side')}
function seek(seconds){pause();t=seconds}
$('reset').onclick=()=>{Object.assign(state,defaults);refresh();changeView('body')}
$('zero').onclick=()=>{seek(0);changeView('near')}
$('start').onclick=()=>{seek(begin);changeView('body')}
$('time').oninput=()=>seek(+$('time').value)
$('play').onclick=()=>{if(playing)return pause();if(t>=finish-.002)t=begin;playing=true;$('play').textContent='暂停'}
const tabs=phases.map(([start,name],i)=>{
 const b=document.createElement('button');b.textContent=name
 b.onclick=()=>{seek(i===6?0:(start+(phases[i+1]?.[0]??1.75))/2);if(view==='near'&&i!==6)changeView('body')}
 $('phases').append(b);return b
})
const bounce=-Math.sqrt(2*(1-.033)/9.81)
function incoming(s){
 const u=s-bounce
 return V(-12*s,0,u<0?.033-5.85*u-4.905*u*u:1-4.905*s*s)
}
const inbound=new T.Line(new T.BufferGeometry().setFromPoints(Array.from({length:151},(_,j)=>incoming(-1.39+j*1.39/150))),new T.LineDashedMaterial({color:0x7bccec,dashSize:.10,gapSize:.09}))
inbound.computeLineDistances();scene.add(inbound)
function resize(){
 const w=host.clientWidth,h=host.clientHeight
 renderer.setSize(w,h);camera.aspect=w/h
 camera.fov=2*Math.atan(Math.tan(43*Math.PI/360)*Math.max(1,1.65/camera.aspect))*180/Math.PI
 camera.updateProjectionMatrix()
}
new ResizeObserver(resize).observe(host);resize();refresh();changeView('body');$('warn').hidden=true
renderer.setAnimationLoop(now=>{
 if(playing){
  t+=Math.min(.08,(now-last)/1000)*+$('rate').value
  if(t>=finish){t=finish;if($('loop').checked)t=begin;else pause()}
 }
 if(tween){
   const u=Math.min(1,Math.max(0,(now-tween.start)/490)),f=u*u*(3-2*u)
   camera.position.lerpVectors(tween.eye,tween.endEye,f)
   controls.target.lerpVectors(tween.target,tween.endTarget,f)
   if(u===1)tween=null
 }
 last=now;pose(t)
 const phase=phases.reduce((n,[start],i)=>t>=start?i:n,0)
 tabs.forEach((b,i)=>b.classList.toggle('active',i===phase))
 $('phase').textContent=String(phase+1).padStart(2,'0')+' / 09   '+phases[phase][1]
 inbound.visible=t<0;ball.visible=t>=-1.39
 if(t<0)ball.position.copy(incoming(t))
 else {
   const j=Math.min(t/DT,current.S.length-1),i=Math.floor(j)
   ball.position.lerpVectors(V(...current.S[i].p),V(...current.S[Math.min(i+1,current.S.length-1)].p),j-i)
   ball.visible=t<current.end+.42
 }
 $('map').style.display=['body','rear','near'].includes(view)?'':'none'
 $('runner').setAttribute('cx',joints[0].position.x)
 $('runner').setAttribute('cy',joints[0].position.z)
 $('dot').setAttribute('cx',ball.position.x)
 $('dot').style.display=ball.visible?'':'none'
 $('time').value=t;$('clock').textContent=t.toFixed(3)+' s'
 controls.update();renderer.render(scene,camera)
})

const armTools=require('./arm.cjs'), example=armTools.synthetic()
let localArm
$('arm').onchange=()=>{
  state.arm={demo:example,local:localArm}[$('arm').value]
  $('armInfo').textContent='模拟击球'
}
$('loadArm').onclick=()=>$('armFile').click()
$('armFile').onchange=async()=>{
  const file=$('armFile').files[0]
  if(!file)return
  try {
    if(file.size>100000)throw Error()
    localArm=armTools.validate(JSON.parse(await file.text()))
    $('arm').options[2].disabled=false
    $('arm').value='local'
    $('arm').onchange()
  } catch {
    $('armInfo').textContent='导入失败，保持原动作'
  } finally { $('armFile').value='' }
}
