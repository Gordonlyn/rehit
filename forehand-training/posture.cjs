// Only 2-D projections. Reject repaired landmarks and degenerate segments.
module.exports=function posture(d,ms){
 const f=(d.frames||[]).filter(r=>Math.abs(r.ms-ms)<=25).sort((a,b)=>Math.abs(a.ms-ms)-Math.abs(b.ms-ms))[0]
 if(!f?.joints)return ''
 const j=i=>{
  const p=f.joints[i]
  return Array.isArray(p)&&p.length>=3&&p.slice(0,3).every(Number.isFinite)&&p[2]>=.55&&p[2]<=1&&!f.interpolated?.includes(i)?p:null
 }
 function axis(i,k){
  const a=j(i),b=j(k)
  if(!a||!b||Math.hypot(a[0]-b[0],a[1]-b[1])<3)return null
  return Math.atan2(a[1]-b[1],a[0]-b[0])*180/Math.PI
 }
 function angle(a,b,limit){
  if(a===null||b===null)return '—'
  const diff=Math.abs(a-b)%(2*limit)
  return Math.round(Math.min(diff,2*limit-diff))+'°'
 }
 const knee=i=>angle(axis(i-2,i),axis(i+2,i),180)
 return ' · 画面投影（非三维发力） 左膝 '+knee(25)+' / 右膝 '+knee(26)+' / 肩髋线夹角 '+angle(axis(11,12),axis(23,24),90)
}
