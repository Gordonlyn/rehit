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
function pose(time){
 const a=state.tilt*Math.PI/180
 // Smooth swing around the grip. The centre velocity at t=0 matches both input components.
 const dx=.55*Math.tanh(time*state.forward/.55),dz=.43*Math.tanh(time*state.up/.43)
 const theta=dx*1.3,phi=dz*1.15
 const centre=V(dx-.033*Math.cos(a),.48*(1-Math.cos(theta)),1+dz-.033*Math.sin(a))
 racket.position.copy(centre)
 racket.rotation.set(-phi,theta,a,'YXZ')
 const hand=V(0,.40,0).applyQuaternion(racket.quaternion).add(centre)
 const q=.35-Math.abs(theta)*.15,turn=.2*theta
 const shoulder=V(-.28+turn,.78,1.36+dz*.25)
 const elbow=shoulder.clone().lerp(hand,.49).add(V(-.09,.035,-.12))
 const points=[V(-.43,1,.88+turn*.2),V(-.43,1.14,.87),V(-.43,.86,.87),V(-.18,1.23,.46),V(-.47,.68,.46),V(-.32,1.34,.08),V(-.73,.67,.08),V(-q,1,1.35),V(-.34-turn,1.2,1.36),shoulder,V(-.18-turn,1.32,1.1),V(.01-turn,1.09,1.24),elbow,hand,V(-q+.05,1,1.6),V(-.13,1.34,.055),V(-.57,.58,.055)]
 joints.forEach((ob,i)=>ob.position.copy(points[i]))
 bones.forEach(([i,j],n)=>limbs[n](points[i],points[j]))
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
function changeView(id){
 view=id
 const [eye,target]=({near:[[1.4,-2.8,1.7],[0,.48,1]],court:[[-6,-5,4.5],[8,0,.48]],top:[[12,0,23],[12,0,0]],side:[[12,-25,6],[12,0,0]]})[id]
 camera.position.copy(V(...eye));controls.target.copy(V(...target));controls.update()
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
 pause();t=0;current=shot(state)
 for(const id in state){$(id).value=state[id];$(id+'O').value=state[id]+$(id).dataset.unit}
 for(const ob of [...paths.children]){paths.remove(ob);ob.geometry.dispose();ob.material.dispose()}
 trace(ref,true);trace(current,false)
 $('time').max=current.end
 const a=current.setup,b=current.first
 $('result').textContent=current.status+(b?.k==='bounce'?'　'+b.p[0].toFixed(2)+' m':'')
 $('compare').textContent=b?.k==='bounce'?'相对默认纵深 '+(b.p[0]-ref.first.p[0]>=0?'+':'')+(b.p[0]-ref.first.p[0]).toFixed(2)+' m':'纵深从近端底线起算'
 $('stats').innerHTML=[['离拍速度',a.speed.toFixed(1)+' m/s'],['出球仰角',a.elev.toFixed(1)+'°'],[a.spin>=0?'上旋':'下旋',Math.round(Math.abs(a.spin))+' rpm']].map(([k,v])=>'<div class="row">'+k+'<b>'+v+'</b></div>').join('')
}
$('preset').onclick=()=>{state.tilt=Math.min(14,state.tilt+3);refresh();changeView('side')}
$('reset').onclick=()=>{Object.assign(state,defaults);refresh();changeView('near')}
$('zero').onclick=()=>{pause();t=0;changeView('near')}
$('time').oninput=()=>{pause();t=+$('time').value}
$('play').onclick=()=>{if(playing)return pause();if(t>=current.end-.002||t===0)t=-.32;playing=true;$('play').textContent='暂停'}
function resize(){
 const w=host.clientWidth,h=host.clientHeight
 renderer.setSize(w,h);camera.aspect=w/h
 camera.fov=2*Math.atan(Math.tan(43*Math.PI/360)*Math.max(1,1.65/camera.aspect))*180/Math.PI
 camera.updateProjectionMatrix()
}
new ResizeObserver(resize).observe(host);resize();refresh();changeView('near');$('warn').hidden=true
renderer.setAnimationLoop(now=>{
 if(playing){
  t+=Math.min(.05,(now-last)/1000)*+$('rate').value
  if(t>.065&&view==='near')changeView('court')
  if(t>=current.end){t=current.end;pause()}
 }
 last=now;pose(t)
 if(t<0)ball.position.copy(V(-12*t,0,1))
 else if(t===current.end&&current.first)ball.position.copy(V(...current.first.p))
 else ball.position.copy(V(...current.S[Math.min(current.S.length-1,Math.round(t/DT))].p))
 $('time').value=t;$('clock').textContent=t.toFixed(3)+' s'
 controls.update();renderer.render(scene,camera)
})
