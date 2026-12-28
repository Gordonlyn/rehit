const {chromium}=require('playwright'),assert=require('node:assert/strict')
;(async()=>{
const b=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
try{
const p=await b.newPage({offline:true});p.setDefaultTimeout(12000)
const errors=[];p.on('pageerror',e=>errors.push(e.message))
await p.goto('file://'+__dirname+'/index.html')
await p.click('#phases button:nth-child(5)')
await p.selectOption('#arm','demo')
const upload=json=>p.setInputFiles('#armFile',{name:'test.json',mimeType:'application/json',buffer:Buffer.from(json)})
await upload(JSON.stringify(require('./arm.cjs').synthetic()))
await p.waitForFunction(()=>document.querySelector('#arm').value==='local')
await upload('[]')
await p.waitForFunction(()=>document.querySelector('#armInfo').textContent.includes('失败'))
assert.equal(await p.inputValue('#arm'),'local')
// Changing shot controls must keep the selected curve and update the result.
for(const result of [/22\.68/,/出界/]){
 await p.click('#preset')
 assert.match(await p.textContent('#result'),result)
 assert.equal(await p.inputValue('#arm'),'local')
}
await p.click('#reset')
assert.match(await p.textContent('#result'),/18\.37/)
assert.equal(await p.inputValue('#arm'),'local')
for(const [width,height] of [[1360,820],[1024,720],[390,844]]){
 await p.setViewportSize({width,height});await p.click('#start');await p.click('#play')
 await p.waitForFunction(()=>Number(document.querySelector('#time').value)>-2.35)
 await p.click('#play');assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 console.log(width,await p.inputValue('#time'))
}
assert.deepEqual(errors,[])
}finally{await b.close()}
})()
