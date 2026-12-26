// Simplified moving plane, effective normal restitution, thin spherical shell.
function collide(v,bat,normal,spin=[0,0,0],e=.55,mu=.25){
  if(![v,bat,normal,spin].every(a=>Array.isArray(a)&&a.length===3&&a.every(Number.isFinite))||
     !Number.isFinite(e)||e<0||e>1||!Number.isFinite(mu)||mu<0||!Math.hypot(...normal))throw Error('invalid input')
  const add=(a,b,k=1)=>a.map((x,i)=>x+k*b[i])
  const cross=([x,y,z],[u,w,t])=>[y*t-z*w,z*u-x*t,x*w-y*u]
  const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0)
  const n=normal.map(x=>x/Math.hypot(...normal)),R=.033,I=.55
  const rel=add(add(v,bat,-1),cross(spin,n),-R)
  const approach=dot(rel,n)
  if(approach>=0)return {contact:false,v,spin}
  const j=-(1+e)*approach,t=add(rel,n,-approach)
  const jt=t.map(x=>-x*Math.min(I/(1+I),mu*j/Math.max(1e-12,Math.hypot(...t))))
  return {contact:true,v:add(add(v,n,j),jt),spin:add(spin,cross(n,jt),-1/(I*R))}
}
if(typeof module!=='undefined')module.exports=collide
