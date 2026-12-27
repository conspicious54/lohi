// Existing 15th at Platte is five lanes wide with a centre turn pocket.
// Fit its 37 terminal vertices, then pull the lane pairs together before
// the 14.60 m curb-to-curb bridge. Do not lift the existing inland walk.
import {axis,center,curb,edge,fall,first,start,end,landing,tie,west,crown,clamp,ease,mix} from './profile.mjs'
import assert from 'node:assert/strict'
const {abs,ceil,floor,min,max}=Math
const white=0xe4e0d2,yellow=0xeeb552,cement=0xbeb8ab
const joints=[0x958c81,0xb3a999,0xbab0a1,0xa99e8f,0xa89c8e]
const at=(a,b,t)=>a.map((x,i)=>mix(x,b[i],t))
export function deck({layer,patch,road},seam){
 assert.equal(seam.length,37)
 const seamZ=f=>{
  const i=clamp((1+f)/2)*36,k=min(35,floor(i))
  return mix(seam[k][2],seam[k+1][2],i-k)
 }
 // f runs from -1 to +1 across the roadway. The crown eases out
 // at the receiving street so that the crossing is flush at all corners.
 // The old road lies on the district terrain, which protrudes by up
 // to 3.15 mm between its last vertices. Cap the seam and ease over
 // the local high spot two metres farther along the gutter.
 const cap=d=>(.006+.046*clamp(d/2))*(1-ease((d-2.2)/5.5))
 const z=(v,f)=>mix(seamZ(f),crown(v)-fall(v)*abs(f),ease((v-tie)/10))+cap(v-tie)
 const pt=(v,f,h=0)=>[center(v)+curb(v)*f,v,z(v,f)+h]
 const lvl=v=>mix(-14.258-.086*max(0,tie+2-v),crown(v),ease((v-209)/7))
 function sidewalk(v,side,out){
  const u=out?edge(v,side)[0]:pt(v,side)[0]
  // Lower the north fork onto PlatteFifteen at the top of its small
  // grade change. The south end meets the older FifteenRow apron.
  const h=side===1?lvl(v):mix(-14.427,crown(v),ease((v-tie)/13))
  return [u,v,h]
 }
 // Finite-thickness concrete deck. Outward faces in Commons U,V,Z.
 const cut=(a,b,c,d,col,s=1)=>s>0?patch(a,b,c,d,col):patch(d,c,b,a,col)
 const bottom=(v,s)=>[edge(v,s)[0],v,v>=start&&v<=end?-10.16:-15.15]
 const skirt=(v,s,span)=>[edge(v,s)[0],v,span?-10.16:-15.15]
 const shade=0x827969
 const rows=[tie]
 for(let j=1;j<40;j++){
  const v=mix(tie,first,j/40)
  if(abs(v-tie-2)>.05&&abs(v-209)>.05)rows.push(v)
 }
 rows.push(tie+2,209)
 rows.sort((a,b)=>a-b)
 for(let v=first;v<=landing;v++)rows.push(v)
 for(let i=1;i<rows.length;i++){
  const a=rows[i-1],b=rows[i],span=a>=start&&b<=end
  // Fan the dense tie into two half-width strips without a T-junction.
  // Even collinear points can separate after float32 cm storage.
  const lanes=a<=first?36:2
  for(let k=0;k<lanes;k++){
   const f=2*k/lanes-1,g=2*(k+1)/lanes-1
   if(i===1){
    const lift=([u,v,h])=>[u,v,h+.006]
    const A=seam[k],B=seam[k+1]
    road(lift(A),lift(B),pt(b,g),pt(b,f))
    patch(A,B,lift(B),lift(A),0x41403e)
   }else if(a===first)road(pt(a,f),pt(a,g),pt(b,0),pt(b,0))
   else road(pt(a,f),pt(a,g),pt(b,g),pt(b,f))
  }
  if(a===first){
   road(pt(a,-1),pt(b,0),pt(b,-1),pt(b,-1))
   road(pt(a,1),pt(b,1),pt(b,0),pt(b,0))
  }
  layer('shell')
  if(span)patch(bottom(a,-1),bottom(b,-1),bottom(b,1),bottom(a,1),0x898884)
  for(const s of [-1,1]){
   const A=sidewalk(a,s,0),B=sidewalk(b,s,0),C=sidewalk(b,s,1),D=sidewalk(a,s,1)
   const L=skirt(a,s,span),R=skirt(b,s,span)
   cut(A,D,C,B,i%6<3?cement:0xc3bbad,s)
   cut(pt(a,s),A,B,pt(b,s),0x91897f,s)
   cut(L,R,C,D,span?0xaba79f:0x958d80,s)
   // The old terrain here is almost half a metre below the fork.
   // Cap the narrow wedge at the level of the lower PlatteFifteen walk.
   if(s===1&&a>=209&&b<=229){
    const infill=(v,k,h=0)=>[mix(edge(v,1)[0],west+8.781,k),v,-14.258+h]
    patch(infill(a,0),infill(a,1),infill(b,1),infill(b,0),i%2?0xb3aa9a:0xb6ac9e)
    if(b===229)patch(infill(b,0),infill(b,1),infill(b,1,-.12),infill(b,0,-.12),shade)
   }
   layer('detail')
   // Scored panels, inner curb coping and asphalt gutter.
   const pave=(t,k,h=.006)=>{
    const p=at(at(A,D,k),at(B,C,k),t)
    p[2]+=h
    return p
   }
   if(a>=first||s<0||a>201){
    cut(pave(0,0),pave(0,.093),pave(1,.093),pave(1,0),0xd6d0c0,s)
    if(i%2===0)cut(pave(0,.093),pave(0,1),pave(.018,1),pave(.018,.093),0x827763,s)
    const gutter=(v,k)=>pt(v,s*(1-k/curb(v)),.007)
    cut(gutter(a,.19),gutter(a,0),gutter(b,0),gutter(b,.19),0x928e85,s)
   }
   // The fascia has a continuous lower arris and dark drip line.
   // Retaining panels are flush against the solid graded approach.
   const face=(t,h,d)=>{
    const [x,y,w]=at(D,C,t)
    return [x+s*d,y,w-h]
   }
   const band=(l,r,h,H,d,c)=>cut(face(l,H,d),face(r,H,d),face(r,h,d),face(l,h,d),c,s)
   if(a>=first&&b<=462){
    band(0,1,.026,.232,.018,0xc9c3b6)
    band(0,1,.232,.276,.012,0x675e54)
    if(!span){
     const foot=a<start?-14.34:-14.67
     const n=ceil((max(C[2],D[2])-foot-.277)/.585)
     for(let j=0;j<n;j++){
      const l=.283+j*.585
      band((floor(a)+j)%2?.012:0,1,l,l+.57,.012,joints[(floor((a+j)/2)+j)%5])
     }
    }
   }
   layer('shell')
  }
 }
 for(const [v,s] of [[start,1],[end,-1]]){
  cut(skirt(v,-1,false),skirt(v,-1,true),skirt(v,1,true),skirt(v,1,false),0x9d9589,s)
 }
 // Outside entry to the bridge sidewalk. Clear ground behind FifteenRow.
 const left=[west-8.781,tie,-14.427],right=[left[0]-1.965,tie,left[2]]
 const front=(p,h)=>[p[0],tie-3,h]
 patch(front(right,-14.35544),front(left,-14.37336),left,right,cement)
 patch(front(left,-14.37336),[left[0],tie-3,-14.74],[left[0],tie,-14.74],left,shade)
 patch(front(right,-14.35544),right,[right[0],tie,-14.74],[right[0],tie-3,-14.74],shade)
 // Scored white lane separators, double yellow and the turn pocket.
 // Paint follows the same crown, with room for gutter inlets at both edges.
 layer('detail')
 function stripe(a,b,mid,w,color){
  for(let i=1;i<rows.length;i++){
   const p=max(a,rows[i-1]),q=min(b,rows[i])
   if(q-p<.001)continue
   const mark=(v,s)=>pt(v,(mid(v)+s*w/2)/curb(v),.013)
   patch(mark(p,-1),mark(p,1),mark(q,1),mark(q,-1),color)
  }
 }
 for(const s of [-1,1]){
  const lane=(v,w,n)=>s*mix(w,n,ease((v-tie)/24))
  stripe(tie,467.3,v=>lane(v,1.636,.115)+.116*(1-ease((v-tie)/24)),.109,yellow)
  stripe(tie,467.3,v=>s*(curb(v)-.49),.117,white)
  for(let v=tie+.23;v<466;v+=8.6)stripe(v,min(467.3,v+3.05),v=>lane(v,5.114,3.535)+.116*(1-ease((v-tie)/24)),.12,white)
  for(const a of [229,264,291,405,438,459]){
   const slot=(d,t,h)=>pt(a+t,s*(1-d/curb(a+t)),h)
   cut(slot(.325,0,.016),slot(.023,0,.016),slot(.023,.72,.016),slot(.325,.72,.016),0x383938,s)
   for(let k=0;k<9;k++){
    const t=.048+.078*k
    cut(slot(.319,t,.02),slot(.027,t,.02),slot(.027,t+.029,.02),slot(.319,t+.029,.02),0x83817a,s)
   }
  }
 }
 for(const v of [start,end]){
  for(const s of [-1,1]){
   for(const [d,h,c] of [[-.068,.009,0xa69f92],[-.031,.018,0x3f4142],[.031,.009,0xa69f92]]){
    const p=(k,t)=>pt(v+t,k,h)
    const t=d===-.031?.062:.037
    cut(p(0,d),p(s,d),p(s,d+t),p(0,d+t),c,s)
   }
  }
 }
 return {tie,west,axis,deckLength:end-start,stations:rows.length}
}
