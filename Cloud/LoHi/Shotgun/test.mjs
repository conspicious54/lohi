import {shotgunExterior} from './ShotgunExterior.mjs'
import assert from 'node:assert/strict'
const make=opts=>{const s=[];shotgunExterior({box:(...x)=>s.push(x)},opts);return s}
let d=make({}),p=make({study:true})
assert.deepEqual(d,make({}))
assert.deepEqual(make({canopy:false,bay:false}),[])
for(const [c,x,y,z,w,h,t,a]of p)assert(/^#[0-9a-f]{6}$/.test(c)&&[x,y,z,w,h,t,a].every(Number.isFinite)&&Math.min(w,h,t)>0&&z>=t/2-1e-6)
for(const [,x,y,z,w,h,t]of make({bay:false}))assert(z-t/2>=4.2||y+h/2<4||y-h/2>9.6)
console.error('PASS',d.length,'detail boxes',d.length*12,'triangles and',p.length,'study boxes')
console.log(JSON.stringify(p))
