import fs from 'node:fs'
import assert from 'node:assert/strict'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
import {curvedBay} from './Bay.mjs'
const base=path.resolve(process.argv[2])
const {shotgunExterior}=await import(pathToFileURL(path.join(base,'ShotgunExterior.mjs')))
const evidence=JSON.parse(fs.readFileSync(path.join(base,'Evidence.json')))
const reference=[],proxy=[]
const old=shotgunExterior({box:(...a)=>proxy.push(a)},{study:true})
shotgunExterior({box:(...a)=>reference.push(a)},{study:true,bay:false})
const original=proxy.filter(a=>!reference.some(b=>JSON.stringify(a)===JSON.stringify(b)))
assert.equal(original.length+reference.length,proxy.length)
const detail=curvedBay(evidence)
assert.deepEqual(detail,curvedBay(evidence))
for(const {pts} of detail.pieces)for(const [x,y,z]of pts){
  assert([x,y,z].every(Number.isFinite))
  assert(y>9.6&&z>=0&&z<=detail.H)
}
fs.mkdirSync('work',{recursive:true})
fs.writeFileSync('work/scene.json',JSON.stringify({reference,original,proxy:old.edge,detail}))
console.log(reference.length,original.length,detail.pieces.length)
