const T=require('three')
const V=(x,y,z)=>new T.Vector3(x,z,-y)
const phases=[[-2.4,'准备'],[-1.94,'垫步'],[-1.59,'调整站位'],[-.96,'转肩引拍'],[-.51,'屈膝蓄力'],[-.2,'向前挥拍'],[-.018,'触球'],[.042,'随挥收拍'],[.75,'回位']]
function ease(a,b,t){
 const u=Math.max(0,Math.min(1,(t-a)/(b-a)))
 return u*u*(3-2*u)
}
function foot(t,left){
 const steps=left?
 [[-2.4,-.56,2.24],[-1.92,-1.62,-.55,2.32],[-1.34,-1.06,-.45,1.82],[-.81,-.51,-.17,1.25],[.74,1.03,-.34,1.84],[1.3,1.57,-.56,2.24]]:
 [[-2.4,-.56,1.76],[-1.92,-1.62,-.58,1.68],[-1.59,-1.32,-.66,1.19],[-1.05,-.79,-.64,.58],[.39,.71,-.45,.92],[1.04,1.29,-.54,1.42],[1.58,1.85,-.56,1.76]]
 let [,x,y]=steps[0]
 for(const [a,b,u,v] of steps.slice(1)){
  if(t<a)break
  if(t<=b){
   const f=ease(a,b,t)
   return V(x+(u-x)*f,y+(v-y)*f,.065+(.085+Math.abs(y-v)*.08)*4*f*(1-f))
  }
  x=u;y=v
 }
 return V(x,y,.065)
}
// Bend toward a pole while keeping both segments equal in length.
function hinge(a,b,pole,length){
 const d=b.clone().sub(a),half=d.length()/2
 d.normalize()
 const perp=pole.clone().addScaledVector(d,-pole.dot(d)).normalize()
 return a.clone().lerp(b,.5).addScaledVector(perp,Math.sqrt(Math.max(0,length*length-half*half)))
}
function sample(t,state){
 const e=(a,b)=>ease(a,b,t),left=foot(t,true),right=foot(t,false)
 const plant=e(-1.55,-.55)-e(.52,1.73)
 const load=e(-.65,-.24)-e(-.24,.09),split=e(-1.94,-1.77)-e(-1.77,-1.57)
 const weight=e(-.27,.23)-e(.43,.89)
 const hip=V(-.56+.10*plant+.14*weight,2-1.08*plant-.11*load+.13*weight,.88-.105*load+.072*split-.065*(e(-1.75,-1.57)-e(-1.57,-1.33)))
 const turn=e(-1.16,-.44)-e(-.27,.13),finish=e(-.11,.29)-e(.52,1.19)
 const shoulderAngle=1.1*turn-.86*finish,hipAngle=.56*(e(-1.1,-.39)-e(-.34,.04))-.42*finish
 const side=(a,w)=>V(Math.sin(a)*w,Math.cos(a)*w,0)
 // Lower the pelvis when the feet spread; never stretch the knee chain.
 for(const [ankle,sign] of [[left,1],[right,-1]]){
  const h=hip.clone().addScaledVector(side(hipAngle,.124),sign)
  const reach=ankle.y+Math.sqrt(Math.max(0,.895**2-(ankle.x-h.x)**2-(ankle.z-h.z)**2))
  hip.y=Math.min(hip.y,reach)
 }
 const chest=hip.clone().add(V(.10+.055*weight,-.045*plant,.49-.025*load))
 const L=chest.clone().add(side(shoulderAngle,.195)),R=chest.clone().sub(side(shoulderAngle,.195))
 const lh=hip.clone().add(side(hipAngle,.124)),rh=hip.clone().sub(side(hipAngle,.124))
 const tilt=state.tilt*Math.PI/180
 const gripReady=chest.clone().add(V(.37,-.07,-.26))
 const hold=e(-1.12,-.54),release=e(.52,1.26)
 const wrist=gripReady.clone().lerp(R.clone().add(V(-.23,-.29,-.29)),hold)
 const x=.38*Math.tanh(t*state.forward*.53/.38),z=.23*Math.tanh(t*state.up*.6/.23)
 const yaw=.94*Math.tanh(t*state.forward*.47/(.4*.94))
 const rise=.57*Math.tanh(t*state.up*.4/(.4*.57))
 const swing=e(-.34,-.07)
 const wrap=e(.045,.39)
 const impact=V(-.033*Math.cos(tilt)+x,.4+.22*e(.01,.18),1-.033*Math.sin(tilt)+z)
 wrist.lerp(impact,swing).lerp(chest.clone().add(V(.16,.28,.095)),wrap).lerp(gripReady,release)
 let theta=1.22*(1-hold)-.86*hold,phi=.88-.48*hold-.65*e(-.54,-.23)
 theta+=(yaw-theta)*swing;phi+=(rise-phi)*swing
 theta+=(3.58-theta)*wrap;phi+=(.61-phi)*wrap
 theta+=(1.22-theta)*release;phi+=(.88-phi)*release
 const q=new T.Quaternion().setFromEuler(new T.Euler(-phi,theta,tilt,'YXZ'))
 const axis=V(0,-1,0).applyQuaternion(q)
 const elbow=hinge(R,wrist,V(-.4,-.65,-1),.325)
 const armWeight=.78*(e(-1.2,-.88)-e(.12,.34))*ease(.01,.16,Math.abs(t))
 require('./arm.cjs').applyArm(state.arm,t,shoulderAngle,R,elbow,wrist,armWeight)
 const centre=wrist.clone().addScaledVector(axis,.40)
 const off=wrist.clone().addScaledVector(axis,.11)
 off.lerp(L.clone().add(V(.48,-.12,-.15)),e(-1.14,-.71)).lerp(L.clone().add(V(.23,.12,-.36)),e(-.32,.17)).lerp(wrist.clone().addScaledVector(axis,.11),e(.8,1.32))
 const knee=V(1,0,0)
 const points=[hip,lh,rh,hinge(lh,left,knee,.455),hinge(rh,right,knee,.455),left,right,chest,L,R,hinge(L,off,V(-.2,.6,-1),.325),off,elbow,wrist,chest.clone().add(V(.06,0,.245)),left.clone().add(V(.18,.05,-.015)),right.clone().add(V(.15,-.10,-.015))]
 return {points,centre,q}
}
module.exports={sample,phases}
