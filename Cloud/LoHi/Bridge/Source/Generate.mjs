import assert from 'node:assert/strict'
import {room} from './RoomKit.mjs'
import {deck} from './Deck.mjs'
import {profile} from './profile.mjs'
import {streetscape} from './Streetscape.mjs'
import {raven} from './Raven.mjs'
import {understructure} from './Understructure.mjs'
import fs from 'node:fs'
const q=Math.SQRT1_2
const world=([u,v,z])=>[.402+q*(u+v),205.975+q*(v-u),z]
function kit(){
 const api=room('PlatteFifteenBridge',.402,205.975,0,-45)
 const asphalt={p:[],n:[],uv:[],rgb:[]}
 function face(dst,points,hex){
  const ws=points.map(world)
  const tint=dst===asphalt?new api.T.Color(hex).toArray():[16,8,0].map(i=>((hex>>i&255)/255)**2.2)
  for(const [a,b,c] of [[0,3,1],[3,2,1]]){
   const [x,y,z]=ws[a],dx=ws[b][0]-x,dy=ws[b][1]-y,dz=ws[b][2]-z
   const ex=ws[c][0]-x,ey=ws[c][1]-y,ez=ws[c][2]-z
   const nx=ey*dz-ez*dy,ny=ez*dx-ex*dz,nz=ex*dy-ey*dx,r=Math.hypot(nx,ny,nz)
   if(r<1e-7)continue
   if(dst===asphalt)assert(nz/r>.99,'Unexpected road grade or winding '+JSON.stringify(points))
   for(const i of [a,b,c]){
    const [X,Y,Z]=ws[i]
    dst.p.push(X,Z,Y);dst.n.push(nx/r,nz/r,ny/r);dst.rgb.push(...tint)
    dst.uv.push((X+Y)*q/9,(Y-X)*q/9)
   }
  }
 }
 const patch=(a,b,c,d,hex)=>face(api.batch(0),[a,b,c,d],hex)
 const road=(a,b,c,d)=>face(asphalt,[a,b,c,d],0x56575b)
 return {...api,patch,road,asphalt}
}

const api=kit(),seam=[[-154.765,196.0694,-14.56],[-154.2771,196.0694,-14.5562],[-153.7893,196.0694,-14.5524],[-153.3014,196.0694,-14.5461],[-152.8136,196.0694,-14.5398],[-152.3258,196.0694,-14.5334],[-151.8379,196.0694,-14.5271],[-151.3501,196.0694,-14.5207],[-150.8623,196.0694,-14.5137],[-150.3744,196.0694,-14.5069],[-149.8866,196.0694,-14.5002],[-149.3988,196.0694,-14.4929],[-148.911,196.0694,-14.4857],[-148.4231,196.0694,-14.4784],[-147.9353,196.0694,-14.4712],[-147.4475,196.0694,-14.4661],[-146.9596,196.0694,-14.4643],[-146.4718,196.0694,-14.4664],[-145.984,196.0694,-14.4685],[-145.4961,196.0694,-14.4706],[-145.0083,196.0694,-14.4727],[-144.5204,196.0694,-14.4766],[-144.0326,196.0694,-14.4817],[-143.5448,196.0694,-14.4867],[-143.0569,196.0694,-14.4924],[-142.5691,196.0694,-14.499],[-142.0813,196.0694,-14.5055],[-141.5934,196.0694,-14.513],[-141.1056,196.0694,-14.5216],[-140.6178,196.0694,-14.5301],[-140.13,196.0694,-14.5386],[-139.6421,196.0694,-14.5471],[-139.1543,196.0694,-14.5554],[-138.6665,196.0694,-14.5684],[-138.1786,196.0694,-14.5896],[-137.6908,196.0694,-14.6109],[-137.2029,196.0694,-14.6321]]
const info=[deck(api,seam),raven(api),understructure(api,profile),streetscape(api,profile)]
api.layer('shell')
const shell=api.batch(0)
api.layer('detail')
const layers=[api.asphalt,shell,api.batch(1),api.batch(0)]
console.log(info,layers.map(l=>l.p.length/9))
function save(name,groups){
 const n=Buffer.alloc(4);n.writeUInt32LE(groups.length)
 const parts=[n]
 for(const {p,n,uv,rgb} of groups){
 const count=p.length/3,out=Buffer.alloc(8+count*39)
 out.writeUInt32LE(count,0);out.writeUInt32LE(count,4)
 for(let i=0;i<count;i++){
 let k=i*35+8
 for(let j of [0,2,1])k=out.writeFloatLE(p[i*3+j]*100,k)
 for(let j of [0,2,1])k=out.writeFloatLE(n[i*3+j],k)
 k=out.writeFloatLE(uv[i*2],k); k=out.writeFloatLE(uv[i*2+1],k)
 for(let j=0;j<3;j++)out[k+j]=Math.round(255*(rgb[i*3+j]??1))
 out.writeUInt32LE(i,8+35*count+i*4)
 }
 parts.push(out)
 }
 fs.writeFileSync(name+'.hall',Buffer.concat(parts),{flag:'wx'})
}
save('Span',layers.slice(1));save('Road',[layers[0]])
