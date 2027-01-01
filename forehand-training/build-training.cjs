const fs=require('fs')
const src=fs.readFileSync('engine.local.cjs','utf8').split('const collide=require')[0]+fs.readFileSync('training.cjs','utf8')
const js=require('esbuild').buildSync({stdin:{contents:src,resolveDir:__dirname},bundle:true,write:false}).outputFiles[0].text
fs.writeFileSync('training.html',fs.readFileSync('training.template','utf8').replace('/*CODE*/',()=>js))
