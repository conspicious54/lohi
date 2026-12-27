// From a project root. Never writes to Content. Refuses to replace a prior stage.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import {room} from './RoomKit.mjs'
import {west34,site,targets} from './West34Infill.mjs'
const flat=process.argv.includes('--study')
const dir=flat?'Review/West34Study':'Review/West34Candidate'
let ground
if(flat) ground=()=>0
else {
 const queue=fs.readFileSync('Review/LoHi/MapQueue.csv','utf8').split(/\r?\n/).find(row=>row.startsWith(site+','))
 assert(queue?.startsWith(site+',generic,building,'),'Template missing or already revised. Check the current survey.')
 const {lyleGround}=await import('./LyleGround.mjs')
 const {ground:g}=lyleGround(-443,-198,-405,-213,[
  ['Terrain_7_7_0','Roads_7_8_136'],['Terrain_8_7_1','Roads_8_7_132'],
  ['Terrain_7_8_6','Roads_8_8_109'],['Terrain_8_8_7','Roads_8_8_109']])
 // NorthwestHorizon.grade() in this tile is the last surveyed profile.
 ground=(x,y)=>g(x,Math.max(y,-404.7085876464844))
}
fs.mkdirSync(dir,{recursive:true})
const areas=[],poses=[]
for(const key of Object.keys(targets)){
 const obj=room('Infill'+key,0,0,0,0)
 const [entry]=west34(obj,ground,[key]),sections=[]
 const buf=obj.serialize()
 assert.equal(buf.readUInt32LE(0),3)
 let off=4,lo=[Infinity,Infinity,Infinity],hi=lo.map(()=>-Infinity)
 for(let j=0;j<3;j++){
  const M=buf.readUInt32LE(off),N=buf.readUInt32LE(off+4);off+=8
  assert(M>0&&N===M&&N%3===0)
  for(let i=0;i<M;i++){
   const A=Array.from({length:8},(_,k)=>buf.readFloatLE(off+i*35+4*k))
   assert(A.every(Number.isFinite)&&Math.abs(Math.hypot(...A.slice(3,6))-1)<.0001)
   for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],A[k]/100);hi[k]=Math.max(hi[k],A[k]/100)}
  }
  off+=35*M
  for(let i=0;i<N;i++) assert.equal(buf.readUInt32LE(off+4*i),i)
  off+=4*N
  sections.push(N/3)
 }
 assert.equal(off,buf.length)
 assert(lo[1]>-462&&hi[1]<-438,'North/south overshoot')
 const record={...entry,lo,hi,triangles:sections}
 areas.push(record)
 const [l,r,n,s]=targets[key]
 const x=(l+r)/2
 for(const [dx,dy,dz] of [[0,-13,1.68],[7,-16,6.2],[-10,-18,1.68]]){
  poses.push([x+dx,n+dy,dz+entry.base,x,n+.32,3.713+entry.base,73].map(m=>m.toFixed(3)).join(' '))
 }
 fs.writeFileSync(dir+'/'+key+'.hall',buf,{flag:'wx'})
}
for(const [i,a] of areas.entries())for(const b of areas.slice(i+1))
 assert(a.lo[0]>b.hi[0]||b.lo[0]>a.hi[0],'Overlapping X')
fs.writeFileSync(dir+'/bounds.json',JSON.stringify({site,flat,areas},null,2)+'\n',{flag:'wx'})
fs.writeFileSync(dir+'/Views.txt',poses.join('\n')+'\n',{flag:'wx'})
console.log(JSON.stringify(areas))
