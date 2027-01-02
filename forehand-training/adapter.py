from pathlib import Path
import sys
src=Path(sys.argv[1]).read_text()
assert src.count('function simulate(){')==1
src=src.replace('function simulate(){',"""const sendShot=document.createElement('button')
sendShot.textContent='导出正手出球 JSON'
sendShot.id='exportShot'
sendShot.style.cssText='position:fixed;bottom:54px;right:14px;z-index:9999;background:#163938;color:white;padding:10px;border-radius:12px'
document.body.append(sendShot)
sendShot.onclick=()=>{
 if(mode==='cal'||!fore()||!val('hit'))return alert('请启用 Forehand 和 Racket collision')
 const a=document.createElement('a')
 a.download='launch-v33.json'
 a.href=URL.createObjectURL(new Blob([JSON.stringify({schema:'rehit-launch/3.3',source:'simulated',launch:shotB()})],{type:'application/json'}))
 a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}
function simulate(){""")
Path('v33-local.html').write_text(src)
