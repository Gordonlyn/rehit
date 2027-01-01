const {classify,summary}=require('./court-training.cjs')
const $=id=>document.getElementById(id)
let speed=25.76,spin=619,external=false
let current,groups=[[],[]],seen=new Set(),session
function stats(){
 $('stats').textContent='基线 '+summary(groups[0])+' ｜ 复练 '+summary(groups[1])
 $('before').disabled=$('after').disabled=!current||seen.has(current.id)
}
function show(p,label,points=[]){
 const v=classify(p,+$('side').value),b=p?.bounce_xy_m
 $('source').textContent=label;$('verdict').textContent=v
 $('coords').textContent=b&&v!=='未知'&&v!=='未过网'?'纵深 '+b[0].toFixed(2)+' m · 横向 '+b[1].toFixed(2)+' m':'无有效过网落点'
 $('tip').textContent=({'命中目标':'保持同一目标，再试一球。','未过网':'下一球先瞄准更高的过网窗口。','出界':'下一球瞄准绿区中心，给边线留出余量。','未知':'请复核触球和落地画面。','界内 · 偏中路或反侧':'下一球把瞄准点移向绿色目标区。'})[v]||'下一球瞄准绿色区域中央。'
 $('line').setAttribute('d',points.map(({p},i)=>(i?'L':'M')+(-p[1])+' '+(23.77-p[0])).join(' '))
 $('dot').style.display='none'
 if(b&&v!=='未知'&&v!=='未过网'){$('dot').style.display='';$('dot').setAttribute('cx',-b[1]);$('dot').setAttribute('cy',23.77-b[0])}
 stats();return v
}
function sim(){
 current=null;$('diff').textContent=''
 const s=+$('side').value,a=+$('angle').value,e=+$('elev').value
 $('ao').textContent=a+'°';$('eo').textContent=e+'°';$('target').setAttribute('x',s===1?-4:2.5)
 $('params').textContent=(external?'v3.3 模拟输入':'模拟预设')+' · '+speed.toFixed(2)+' m/s · '+spin.toFixed(0)+' rpm。'
 const r=run({x:0,y:-2*s,z:1,speed,azim:a*s,elev:e,spin},{gravity:9.81,wind:0,drag:true,lift:true,rho:density(1013,20),net:true,ground:true,bounce:.75,grip:.55,rubs:true},3)
 const f=r.ev.find(x=>['bounce','net'].includes(x.k))
 return show(f?{net_clear:f.k==='bounce'&&f.p[0]>11.885,bounce_xy_m:f.p.slice(0,2)}:null,'物理模拟 · 不计入实测',r.S.slice(0,Math.ceil((f?.t||0)/DT)+1))
}
$('angle').oninput=$('elev').oninput=sim
$('side').onchange=()=>{groups=[[],[]];seen.clear();session=null;sim()}
$('reset').onclick=()=>{speed=25.76;spin=619;external=false;$('angle').value=13;$('elev').value=8.5;sim()}
$('retry').onclick=()=>{const a=+$('angle').value;if(a>24){$('diff').textContent='已接近角度上限';return}const old=sim();$('angle').value=a+2;const now=sim();$('diff').textContent='模拟 '+a+'° '+old+' → '+(a+2)+'° '+now}
$('speak').onclick=()=>{if(!window.speechSynthesis){$('diff').textContent='设备不支持朗读';return}speechSynthesis.cancel();const u=new SpeechSynthesisUtterance($('tip').textContent);u.lang='zh-CN';speechSynthesis.speak(u)}
async function read(id){const f=$(id).files[0];if(!f||f.size>1e7)throw Error();return JSON.parse(await f.text())}
$('file').onchange=async()=>{
 current=null;stats();$('diff').textContent=''
 try{
 const d=await read('file'),sign=+$('side').value
 if(d.schema!=='rehit-training/0.1'||!d.session_id||!d.shot_id||JSON.stringify(d.goal.target_x_m)!=='[15,20]'||JSON.stringify(d.goal.target_y_m)!==(sign===1?'[2.5,4]':'[-4,-2.5]')||d.goal.route!=='crosscourt'||d.goal.stroke!=='forehand')throw Error()
 const real=['observed','manual'].includes(d.source)&&d.observed&&(!d.observed.source||['observed','manual'].includes(d.observed.source))
 if(!real&&d.source!=='simulated')throw Error()
 if(real&&session&&session!==d.session_id)throw Error()
 const v=show(real?d.observed:d.prediction,real?'导入实测 · '+d.shot_id:'导入模拟 · 不计入实测')
 if(real){current={id:d.shot_id,v};session=d.session_id;stats()}
 }catch{show(null,'导入失败 · 核对场次、目标区与记录格式')}
 $('file').value=''
}
;['before','after'].forEach((id,i)=>$(id).onclick=()=>{if(current&&!seen.has(current.id)){groups[i].push(current.v);seen.add(current.id);stats()}})
$('check').onclick=async()=>{
 try{
 const d=await read('pose'),a=await read('sound'),hit=d.events.contact
 if(hit.source!=='manual'||!Number.isFinite(hit.ms)||a.source!=='audio-candidate')throw Error()
 const near=a.events.filter(x=>Number.isFinite(x.ms)&&Math.abs(x.ms-hit.ms)<=100)
 const frame=d.series.filter(x=>Math.abs(x.ms-hit.ms)<=25).sort((x,y)=>Math.abs(x.ms-hit.ms)-Math.abs(y.ms-hit.ms))[0]
 $('diagnostic').textContent='人工标记 '+hit.ms+' ms · 投影肘角 '+(Number.isFinite(frame?.elbow)&&!frame.repaired?frame.elbow.toFixed(1)+'°':'待复核')+' · ±100 ms 内声音候选 '+(near.map(x=>x.ms+' ms').join('、')||'无')+'。请核实同源与传播延迟。'+require('./posture.cjs')(d,hit.ms)
 }catch{$('diagnostic').textContent='请加载人工确认触球的时序报告和声音候选文件。'}
}
sim()

$('launch').onchange=async()=>{
 try{
  const d=await read('launch'),l=d.launch
  if(d.schema!=='rehit-launch/3.3'||d.source!=='simulated'||![l.elev,l.speed,l.spin].every(Number.isFinite)||Math.abs(l.elev)>89||l.speed<=0||l.speed>100||Math.abs(l.spin)>20000)throw Error()
  speed=l.speed;spin=l.spin;external=true;$('elev').value=l.elev;sim()
 }catch{$('diff').textContent='出球文件无效，保留原参数'}
 $('launch').value=''
}
