#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
import { readFileSync, writeFileSync } from 'node:fs'
const args = process.argv.slice(2)
const usage = 'node compare.mjs reference.png before.png after.png new-review.html [x,y,width,height ...]'
if (args.includes('--help')) {
  console.log(usage + '\nSupply opaque, aligned PNGs of equal size. Each box uses source pixels from the top left.\nExample: node compare.mjs front.png base.png trial.png review.html 100,80,90,40\nOpen the private self-contained output locally. It embeds all three images.')
  process.exit(0)
}

try {
  if (args.length < 4 || !/\.html$/i.test(args[3])) throw Error(usage)
  const inputs = args.slice(0,3).map(f => readFileSync(f))
  const w = inputs[0].readUInt32BE(16), h = inputs[0].readUInt32BE(20)
  for (const buf of inputs) {
    if (buf.length < 33 || buf.toString('hex',0,8) !== '89504e470d0a1a0a' ||
        buf.toString('ascii',12,16) !== 'IHDR' || !w || !h ||
        buf.readUInt32BE(16) !== w || buf.readUInt32BE(20) !== h)
      throw Error('Export three PNG files with the same pixel dimensions. Check framing before measuring.')
  }
  const boxes = [[0,0,w,h]]
  for (const raw of args.slice(4)) {
    const [x,y,a,b] = raw.split(',').map(Number)
    if (!/^\d+,\d+,\d+,\d+$/.test(raw) || !a || !b || x+a>w || y+b>h)
      throw Error('Choose a positive crop inside the frame. ' + usage)
    boxes.push([x,y,a,b])
  }
  const uris = inputs.map(b => 'data:image/png;base64,' + b.toString('base64'))
  writeFileSync(args[3], `<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Portrait comparison</title>
<style>body{background:#17181c;color:#eee;font:16px/1.5 system-ui;margin:2vw}header{display:flex;flex-wrap:wrap;gap:12px;align-items:center}button,select{background:#30323b;color:white;border:1px solid #777;border-radius:5px;font:inherit;padding:4px}canvas{max-width:100%;height:auto;display:block;margin:auto}output{font-variant-numeric:tabular-nums}p{margin:.6em 0}</style>
<header><label>Crop <select id="crop"></select></label>
<label>Render <select id="version"><option value="2">After</option><option value="1">Before</option></select></label>
<label>Compare <select id="mode"><option>Overlay</option><option>Wipe</option><option>Difference × 3</option><option>Side by side</option></select></label>
<label>Size <select id="zoom"><option value="0">Fit</option><option value="1">1×</option><option value="2">2×</option><option value="4">4×</option></select></label>
<label>Reference <input type="range" value="50" id="mix"></label><output id="amount"></output></header>
<p><output id="stats">Decoding…</output></p><div style="overflow:auto;max-height:76vh"><canvas id="view"></canvas></div>
<p>Move over the image to sample source pixels. The difference view amplifies absolute RGB residuals.</p><output id="pixel"></output>
<script>
const id=k=>document.getElementById(k), boxes=${JSON.stringify(boxes)}, view=id('view'), ctx=view.getContext('2d',{willReadFrequently:true})
const images=${JSON.stringify(uris)}.map(src=>{const im=new Image();im.src=src;return im})
boxes.forEach((b,i)=>id('crop').add(new Option((i?'Region '+i:'Frame')+' · '+b.join(','),String(i))))
let box, data
function selectBox(){
  box=boxes[id('crop').value]
  const [x,y,w,h]=box
  view.width=w;view.height=h
  data=images.map(im=>{
    ctx.clearRect(0,0,w,h)
    ctx.drawImage(im,x,y,w,h,0,0,w,h)
    const pixels=ctx.getImageData(0,0,w,h).data
    for(let i=3;i<pixels.length;i+=4)if(pixels[i]!==255)throw Error('Composite the inputs over the same opaque background first.')
    return pixels
  })
  const mae=data.slice(1).map(p=>{
    let sum=0
    for(let i=0;i<p.length;i+=4)for(let c=i;c<i+3;c++)sum+=Math.abs(p[c]-data[0][c])
    return (sum/(3*w*h)).toFixed(2)
  })
  id('stats').textContent='Mean absolute RGB error (0–255) · Before '+mae[0]+' · After '+mae[1]
  draw()
}
function draw(){
  const [, ,w,h]=box, i=Number(id('version').value), m=id('mode').selectedIndex, k=id('mix').value/100
  id('mix').disabled=m>1
  id('amount').textContent=m>1?'':id('mix').value+'%'
  view.width=m===3?2*w:w
  const scale=Number(id('zoom').value)
  view.style.maxWidth=scale?'none':'100%'
  view.style.width=scale?view.width*scale+'px':'auto'
  view.style.imageRendering=scale>1?'pixelated':'auto'
  const paint=(index,x=0)=>ctx.drawImage(images[index],...box,x,0,w,h)
  if(m===3){paint(0);paint(i,w);return}
  if(m===2){
    const out=ctx.createImageData(w,h)
    for(let j=0;j<out.data.length;j++)out.data[j]=j%4===3?255:3*Math.abs(data[0][j]-data[i][j])
    ctx.putImageData(out,0,0);return
  }
  paint(i)
  ctx.save()
  if(m===1){ctx.beginPath();ctx.rect(0,0,k*w,h);ctx.clip()}else ctx.globalAlpha=k
  paint(0);ctx.restore()
}
view.onpointermove=e=>{
  if(!data)return
  const [x,y,w,h]=box, r=view.getBoundingClientRect()
  const u=Math.floor((e.clientX-r.left)*view.width/r.width)%w
  const v=Math.min(h-1,Math.floor((e.clientY-r.top)*h/r.height)), j=(v*w+u)*4
  id('pixel').textContent=[x+u,y+v].join(',')+' · Reference / Before / After · '+data.map(a=>a.slice(j,j+3).join(',')).join(' / ')
}
const failed=e=>{data=null;ctx.clearRect(0,0,view.width,view.height);id('stats').textContent=e.message||'Check the PNG files.'}
Promise.all(images.map(im=>im.decode())).then(()=>{
  id('crop').onchange=()=>{try{selectBox()}catch(e){failed(e)}}
  for(const name of ['version','mode','mix','zoom'])id(name).oninput=()=>{if(data)draw()}
  selectBox()
}).catch(failed)
</script></html>`, {flag:'wx'})
  console.log('Created',args[3],w+'×'+h,'with',boxes.length-1,'regions. Keep this review local.')
} catch (e) {
  console.error(e.code==='EEXIST'?'Choose a new output path. The existing file was preserved.':e.message)
  process.exitCode=1
}
