function classify(p,sign){
 if(p?.net_clear===false)return '未过网'
 if(p?.net_clear!==true)return '未知'
 if(p.in_bounds===false&&!p.bounce_xy_m)return '出界'
 const b=p.bounce_xy_m
 if(!Array.isArray(b)||b.length!==2||!b.every(Number.isFinite))return '未知'
 const [x,y]=b
 if(x<=11.885)return '未知'
 const inside=x<=23.77&&Math.abs(y)<=4.115
 if(p.in_bounds!=null&&p.in_bounds!==inside)return '未知'
 if(!inside)return '出界'
 if(x>=15&&x<=20&&y*sign>=2.5&&y*sign<=4)return '命中目标'
 return y*sign<2.5?'界内 · 偏中路或反侧':'界内 · 偏离目标'
}
function summary(group){
 const valid=group.filter(v=>v!=='未知')
 return valid.length?valid.filter(v=>v==='命中目标').length+'/'+valid.length+' 命中，未知 '+(group.length-valid.length):'尚无有效球 · 未知 '+group.length
}
module.exports={classify,summary}
