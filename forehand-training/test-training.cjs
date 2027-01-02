const a=require('node:assert/strict'),{classify,summary}=require('./court-training.cjs')
for(const [b,s,v] of [[[15,2.5],1,'命中目标'],[[20,-4],-1,'命中目标'],[[18,1],1,'界内 · 偏中路或反侧'],[[24,1],1,'出界'],[null,1,'未知'],[[18,4.2],1,'出界'],[[21,3],1,'界内 · 偏离目标']])a.equal(classify({net_clear:true,bounce_xy_m:b},s),v)
a.equal(classify({net_clear:false},1),'未过网')
a.equal(summary(['命中目标','未知','出界']),'1/2 命中，未知 1')
console.log('9 court checks OK')
const posture=require('./posture.cjs'),frame={ms:100,joints:{23:[5,0,1],25:[5,5,1],27:[10,5,1]}}
a.match(posture({frames:[frame]},100),/左膝 90°/)
frame.interpolated=[25]
a.match(posture({frames:[frame]},100),/左膝 —/)
a.equal(posture({frames:[frame]},200),'')
