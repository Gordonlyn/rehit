const c=require('./contact.cjs'),a=require('node:assert/strict')
const z=[0,0,0],n=[1,0,0],v=[-10,0,0]
a.deepEqual(c(v,z,n,z,1).v,[10,0,0])
a.equal(c(n,z,n).contact,false)
a.equal(c(v,[10,0,0],n,z,.5).v[0],20)
a.equal(c([-10,3,0],z,n,z,.5,0).v[1],3)
let r=c([-10,3,0],z,n)
a.ok(Math.abs(r.v[1]-.033*r.spin[2])<1e-8)
a.throws(()=>c(v,z,z))
const {shot,defaults}=require('./engine.local.cjs')
for(const [tilt,status,depth] of [[0,'触网',11.885],[4,'界内',18.37],[7,'界内',22.68],[10,'出界',27.02]]){
 const r=shot({...defaults,tilt})
 a.equal(r.status,status)
 a.ok(Math.abs(r.first.p[0]-depth)<.006)
 console.log(tilt,r.status,r.first.p[0].toFixed(3),r.setup.speed.toFixed(2),r.setup.elev.toFixed(2),Math.round(r.setup.spin))
}
for(const forward of [6,12,18])for(const up of [0,5,10])for(let tilt=-6;tilt<=14;tilt+=.5){
 const r=shot({forward,up,tilt})
 a.ok(r.S.every(s=>[...s.p,...s.v,...s.w].every(Number.isFinite)))
 a.ok(r.end>0)
}
console.log('369 grid cases OK')
const {sample}=require('./swing.cjs')
const T=require('three')
const grip=new T.Vector3(0,0,-.4)
for(const curve of [undefined,require("./arm.cjs").synthetic()]) for(const params of [defaults,{forward:6,up:0,tilt:-6},{forward:18,up:10,tilt:14}]){
 const state={...params,arm:curve}
 const start=sample(-2.4,state),end=sample(2.12,state)
 start.points.forEach((p,i)=>a.ok(p.distanceTo(end.points[i])<1e-8))
 let prev=start
 for(let i=-480;i<=424;i++){
  const r=sample(i/200,state),p=r.points
  a.ok(grip.clone().applyQuaternion(r.q).add(r.centre).distanceTo(p[13])<1e-8)
  a.ok(Math.min(p[5].y,p[6].y)>=.065)
  for(const [i,j,len] of [[1,3,.455],[3,5,.455],[2,4,.455],[4,6,.455],[8,10,.325],[10,11,.325],[9,12,.325],[12,13,.325]]){
    a.ok(Math.abs(p[i].distanceTo(p[j])-len)<.0001)
  }
  a.ok(r.centre.distanceTo(prev.centre)<.13)
  prev=r
 }
 const normal=new T.Vector3(1,0,0).applyQuaternion(sample(0,state).q)
 a.ok(normal.multiplyScalar(.033).add(sample(0,state).centre).distanceTo(new T.Vector3(0,1,0))<1e-7)
 const velocity=sample(1e-6,state).centre.sub(sample(-1e-6,state).centre).multiplyScalar(5e5)
 a.ok(velocity.distanceTo(new T.Vector3(state.forward,state.up,0))<1e-4)
}
console.log('5430 poses, grip, limb lengths, loop and impact checks OK')
const {validate,synthetic}=require('./arm.cjs')
const arm=validate(synthetic())
a.throws(()=>validate(arm.slice(1)))
for(const bad of [NaN,'1',Infinity,2,null]){
 const rows=synthetic();rows[5][0]=bad
 a.throws(()=>validate(rows))
}
a.ok(sample(-.45,{...defaults,arm}).points[12].distanceTo(sample(-.45,defaults).points[12])>.01)
a.deepEqual(sample(0,{...defaults,arm}),sample(0,defaults))
console.log('Arm input and contact invariants OK')
a.throws(()=>validate(synthetic().slice(1)), /176/)
for (const invalid of [[0,0,0,1,1,0,0],[1,0,0,1,0,0,0],[1,0,0,-.01,1,0,0],[1,0,0,1,1,0]]) {
 const rows=synthetic()
 rows[rows.length-1]=invalid
 a.throws(()=>validate(rows), /方向或伸展比例无效/)
}
console.log('Arm sample count and malformed final frame checks OK')
