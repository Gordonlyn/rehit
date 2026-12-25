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
