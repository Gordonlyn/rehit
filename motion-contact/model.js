const collide=require('./contact.cjs')
const defaults={forward:12,up:5,tilt:4}
function shot({forward,up,tilt}){
 const a=tilt*Math.PI/180,normal=[Math.cos(a),0,Math.sin(a)]
 const hit=collide([-12,0,0],[forward,0,up],normal)
 const setup={x:0,y:0,z:1,speed:len(hit.v),azim:0,elev:Math.atan2(hit.v[2],hit.v[0])*180/Math.PI,spin:hit.spin[1]*30/Math.PI}
 const E={gravity:9.81,wind:0,drag:true,lift:true,rho:density(1013,20),net:true,ground:true,bounce:.75,grip:.55,rubs:true}
 const result=run(setup,E,3)
 const first=result.ev.find(e=>e.k==='bounce'||e.k==='net')
 const end=first?.t??(result.S.length-1)*DT
 const status=!first?'超出演示范围':first.k==='net'?'触网':first.p[0]<NETX?'未过网':first.p[0]>LEN?'出界':'界内'
 return {setup,normal,S:result.S,first,end,status}
}
module.exports={shot,defaults,DT}
