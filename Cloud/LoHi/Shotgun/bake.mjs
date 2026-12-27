// Export only the detachable detail on an unplaced local frame.
import assert from 'node:assert/strict'
import {mkdirSync, writeFileSync} from 'node:fs'
import {join} from 'node:path'
import {room} from '../Bridge/Source/RoomKit.mjs'
import {shotgunExterior} from './ShotgunExterior.mjs'

const out=process.argv[2]
assert(out && process.argv.length===3, 'Provide one new output directory')
function build(opts) {
  const kit=room('WestCanopyAndBay',0,0,0,0)
  shotgunExterior(kit,opts)
  const {p,n,uv,rgb}=kit.batch(0)
  assert(p.length%9===0 && p.length===n.length && p.length===rgb.length && p.length/3===uv.length/2)
  for(const values of [p,n,uv,rgb]) assert(values.every(Number.isFinite))
  for(let k=0;k<p.length;k+=3){
    const [x,z,y]=p.slice(k,k+3)
    assert(z>=-1e-5)
    assert(!(x<0&&y>=4&&y<=9.6&&z<4.2),'Unexpected low vertex in the canopy opening')
  }
  return {data:kit.serialize(false,true),faces:p.length/9}
}
const variants={Canopy:{bay:false},Bay:{canopy:false},Details:{}}
const result=Object.fromEntries(Object.entries(variants).map(([id,opts])=>[id,build(opts)]))
assert.equal(result.Details.faces,2424)
assert.equal(result.Canopy.faces+result.Bay.faces,result.Details.faces)
assert.deepEqual(result.Details.data,build({study:false}).data)
mkdirSync(out,{recursive:false})
for(const [id,{data,faces}] of Object.entries(result)){
  writeFileSync(join(out,id+'.hall'),data,{flag:'wx'})
  console.log(id,faces)
}
