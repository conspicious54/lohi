// Bake structural, luminous and decorative sections separately. Local units are metres.
import {streetArt} from './StreetArt.mjs'
import fs from 'node:fs'
import assert from 'node:assert/strict'
const iron='#1c2427',brass='#bd8747',teal='#185653',oat='#eedfc8',walnut='#623c2a',
  oak='#b57945',claret='#803f32',tile='#ccd8d3',steel='#818f95',ink='#243441',cream='#fff6e0'
const pi=Math.PI
export function room(name,...origin){
 const a=streetArt()
 const {box,pole,frame,emit,T,V,batch}=a
 const layer=k=>frame(k,...origin)
 function disc(m,x,y,z,r,h,r2=r,n=16){pole(m,[x,y,z],[x,y,z+h],r,r2,n)}
 function oval(m,x,y,z,l,w,h){
  emit(new T.SphereGeometry(1,12,8).scale(l/2,h/2,w/2),m,V(x,y,z))
 }
 function serialize(mirrorX=false,single=false){
  const collision=name==='Kitchen'
  const sections=single?[['shell',0]]:[['shell',0],['detail',1],['detail',0],...(collision?[['collision',0]]:[])]
  const pieces=[Buffer.from([sections.length,0,0,0])]
  for(const [zone,slot] of sections){
   layer(zone)
   const {p,n,uv,rgb}=batch(slot),count=p.length/3
   assert(count>0&&count%3===0)
   const out=Buffer.alloc(8+39*count)
   out.writeInt32LE(count,0);out.writeInt32LE(count,4)
   for(let k=0;k<count;k++){
    // Mirroring a room reverses the triangle winding as well as the X normals.
    const i=k*3,t=8+35*k
    let q=t
    for(const j of [0,2,1])q=out.writeFloatLE((mirrorX&&j===0?2*origin[0]-p[i]:p[i+j])*100,q)
    for(const j of [0,2,1])q=out.writeFloatLE(mirrorX&&j===0?-n[i]:n[i+j],q)
    q=out.writeFloatLE(uv[k*2],q);q=out.writeFloatLE(uv[k*2+1],q)
    for(let j=0;j<3;j++)out[q+j]=Math.round((rgb[i+j]??1)*255)
    out.writeUInt32LE(mirrorX?k+2-2*(k%3):k,8+count*35+4*k)
   }
   pieces.push(out)
  }
  return Buffer.concat(pieces)
 }
 function write(mirrorX=false,single=false){
  fs.writeFileSync('Content/StreetData/'+name+'.hall',serialize(mirrorX,single))
 }
 function bottle(x,y,z,k){
  const tone=[teal,claret,'#56652f',ink,'#b05821'][k%5],h=.171+k%4*.024
  disc(tone,x,y,z,.05,h);disc(tone,x,y,z+h,.05,.048,.022)
  disc(tone,x,y,z+h+.048,.022,.088);disc(oat,x,y,z+.033,.051,.084)
  disc(brass,x,y,z+h+.13,.024,.025)
 }
 layer('shell')
 return {...a,layer,write,serialize,disc,oval,bottle}
}
