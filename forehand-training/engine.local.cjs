const PY={"constants":{"mass":0.0577,"radius":0.033,"cd":0.51,"inertia_k":0.55,"r_dry":287.05,"dt":0.004166666666666667,"g":9.81,"net_x":11.885}};
// f: the rule that turns the state now into the state a moment later. SI units.
// e = {which laws are on, and the court state they use: gravity, rho, wind, bounce, grip}.
// State s = {p:[x,y,z], v:[..], w:[..]} with x along the court, y left, z up; w is spin in rad/s.
const {radius:R,mass:MASS,cd:CD,net_x:NETX,dt:DT,inertia_k:SHELL,r_dry:RDRY}=PY.constants,LEN=23.77,HW=6.399,ROLL=.05;
const netTop=y=>.914+.156*Math.pow(Math.min(Math.abs(y)/HW,1),1.15);
const len=v=>Math.hypot(v[0],v[1],v[2]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],plus=(a,b,k=1)=>[a[0]+b[0]*k,a[1]+b[1]*k,a[2]+b[2]*k];
function forces(v,w,e){ // accelerations from each part of the environment
  const u=[v[0]-(e.wind||0),v[1],v[2]],s=len(u),k=e.rho*Math.PI*R*R/(2*MASS),g=[0,0,-e.gravity];
  const drag=e.drag?u.map(n=>-k*CD*s*n):[0,0,0];let lift=[0,0,0];
  if(e.lift&&s>1e-6){const c=cross(w,u),n=len(c);if(n>1e-6){const S=R*n/(s*s),cl=S/(2*S+1);lift=c.map(q=>k*cl*s*s/n*q)}}
  return {gravity:g,drag,lift};
}
const acc=(v,w,e)=>{const f=forces(v,w,e);return plus(plus(f.gravity,f.drag),f.lift)};
function air(s,e,dt){const a1=acc(s.v,s.w,e),v2=plus(s.v,a1,dt/2),a2=acc(v2,s.w,e),v3=plus(s.v,a2,dt/2),a3=acc(v3,s.w,e),v4=plus(s.v,a3,dt),a4=acc(v4,s.w,e);
  return {p:s.p.map((n,i)=>n+dt/6*(s.v[i]+2*v2[i]+2*v3[i]+v4[i])),v:s.v.map((n,i)=>n+dt/6*(a1[i]+2*a2[i]+2*a3[i]+a4[i])),w:s.w}}
function rub(s,limit){ // friction where ball meets ground: slows the slide, changes the spin
  const u=[s.v[0]-s.w[1]*R,s.v[1]+s.w[0]*R],n=Math.hypot(...u);if(n<1e-9)return s;const j=Math.min(limit,n/(1+1/SHELL)),d=[-j*u[0]/n,-j*u[1]/n,0];
  return {p:s.p,v:plus(s.v,d),w:plus(s.w,cross([0,0,-R],d),1/(SHELL*R*R))}}
function bounce(s,e){const vz=-s.v[2],r=rub(s,e.grip*(1+e.bounce)*vz),up=e.bounce*vz;return {p:[s.p[0],s.p[1],R],v:[r.v[0],r.v[1],up<.25&&e.gravity?0:up],w:r.w}}
const lying=(s,e)=>s.p[2]<=R+1e-9&&s.v[2]===0&&e.gravity>0&&e.ground;
const support=(s,e)=>lying(s,e)?Math.max(0,e.gravity-forces(s.v,s.w,e).lift[2]):0;
function f(s,e,dt=DT,ev=null,t=0,depth=0){
  if(lying(s,e)){const N=support(s,e);let r=rub(s,e.grip*N*dt);const a=forces(r.v,r.w,e),v=plus(r.v,[a.drag[0]+a.lift[0],a.drag[1]+a.lift[1],0],dt),h=Math.hypot(v[0],v[1]),q=e.rubs?ROLL*N*dt:0;
    if(h<=q)return {p:s.p,v:[0,0,0],w:e.rubs?[0,0,0]:r.w};const k=(h-q)/h,nv=[v[0]*k,v[1]*k,0];return {p:plus(s.p,nv,dt),v:nv,w:[r.w[0]*k,r.w[1]*k,r.w[2]*(e.rubs?.995:1)]}}
  const n=air(s,e,dt);if(depth>6)return n;let lo=0,hi=1,hit=null;
  const under=q=>e.ground&&q.p[2]<R&&q.v[2]<0,side=Math.sign(s.p[0]-NETX)||1,over=q=>e.net&&(q.p[0]-NETX)*side<0;
  const first=test=>{let a=0,b=1;for(let i=0;i<24;i++){const m=(a+b)/2;test(air(s,e,dt*m))?b=m:a=m}return b};
  const tg=under(n)?first(under):2,tn=over(n)?first(over):2;if(tg>1&&tn>1)return n;
  if(tn<=tg){const c=air(s,e,dt*tn),gap=c.p[2]-R-netTop(c.p[1]);
    if(gap<0&&Math.abs(c.p[1])<HW){const b={p:[NETX+side*.004,c.p[1],c.p[2]],v:[-c.v[0]*.08,c.v[1]*.3,c.v[2]*.3],w:c.w.map(q=>q*.2)};ev&&ev.push({k:'net',t:t+dt*tn,p:c.p,gap,J:MASS*len(plus(b.v,c.v,-1))});return f(b,e,dt*(1-tn),ev,t+dt*tn,depth+1)}
    ev&&ev.push({k:'over',t:t+dt*tn,p:c.p,gap});if(tg>1)return n}
  const h=air(s,e,dt*tg),c=bounce(h,e);ev&&ev.push({k:'bounce',t:t+dt*tg,p:c.p,a:h.v,b:c.v,J:MASS*len(plus(c.v,h.v,-1))});return f(c,e,dt*(1-tg),ev,t+dt*tg,depth+1)}
const density=(hPa,C)=>hPa*100/(RDRY*(C+273.15)); // dry air
function start(a){const e=a.elev*Math.PI/180,z=a.azim*Math.PI/180,w=a.spin*Math.PI/30;return {p:[a.x,a.y,a.z],v:[a.speed*Math.cos(e)*Math.cos(z),a.speed*Math.cos(e)*Math.sin(z),a.speed*Math.sin(e)],w:[-Math.sin(z)*w,Math.cos(z)*w,0]}}
function run(a,e,max=8){let s=start(a);const S=[s],ev=[];let end='time';for(let i=0;i<max/DT;i++){s=f(s,e,DT,ev,i*DT);S.push(s);if(lying(s,e)&&len(s.v)+len(s.w)===0){end='rest';break}if(s.p[2]<-R*2){end='fell';break}if(s.p[0]<-6.4||s.p[0]>LEN+6.4||Math.abs(s.p[1])>9.14||s.p[2]>30){end='out';break}}return {S,ev,end}}

const collide=require('./contact.cjs')
const defaults={forward:12,up:5,tilt:4}
function shot({forward,up,tilt,wind=0}){
 const a=tilt*Math.PI/180,normal=[Math.cos(a),0,Math.sin(a)]
 const hit=collide([-12,0,0],[forward,0,up],normal)
 const setup={x:0,y:0,z:1,speed:len(hit.v),azim:0,elev:Math.atan2(hit.v[2],hit.v[0])*180/Math.PI,spin:hit.spin[1]*30/Math.PI}
 const E={gravity:9.81,wind,drag:true,lift:true,rho:density(1013,20),net:true,ground:true,bounce:.75,grip:.55,rubs:true}
 const result=run(setup,E,3)
 const first=result.ev.find(e=>e.k==='bounce'||e.k==='net')
 const end=first?.t??(result.S.length-1)*DT
 const status=!first?'超出演示范围':first.k==='net'?'触网':first.p[0]<NETX?'未过网':first.p[0]>LEN?'出界':'界内'
 return {setup,normal,S:result.S,first,end,status}
}
function scenarios({forward,up,tilt}){
 const cases=[['逆风 3 m/s',0,-3],['无风基准',0,0],['顺风 3 m/s',0,3],['无风 · 拍面 −2°',-2,0],['无风 · 拍面 +2°',2,0]]
 return cases.map(([label,delta,wind])=>{
  const {first,status}=shot({forward,up,tilt:tilt+delta,wind})
  return {label,status,depth:first?.k==='bounce'?first.p[0]:null}
 })
}
module.exports={scenarios,shot,defaults,DT}
