// 2301 15th, October 2025. Two metal tubes on tapering brackets over
// plain cast concrete. See Streetscape.md for the longer game approaches.
import {profile as defaultProfile} from './profile.mjs'

export function streetscape({layer,patch,box,disc},profile=defaultProfile){
 const {first,last,start,end,edge}=profile
 const stats={posts:0,railMetres:0,returns:0,fixtures:0}
 const {ceil,PI,sin,cos}=Math
 const concrete=0xbabab4,bevel=0xd2cec1
 for(const side of [-1,1]){
  // D is measured inward from the outer sidewalk edge. All profiles
  // share stations, so the longitudinal seams also meet on the ramps.
  const at=(v,d,h)=>{
   const [u,y,z]=edge(v,side)
   return [u-side*d,y,z+h]
  }
  const quad=(a,b,c,d,col)=>side===1?patch(a,b,c,d,col):patch(a,d,c,b,col)
  // Sweep a closed profile through a pair of stations. The first edge
  // moves from bottom to top on the water side of the concrete.
  function band(a,b,shape,colors,top=0){
   const ring=(v,t)=>shape.map(([d,h])=>at(v,d,h+(h>0?t:0)))
   const A=ring(a,0),B=ring(b,top)
   for(let j=0;j<A.length;j++){
    const k=(j+1)%A.length
    quad(A[j],B[j],B[k],A[k],colors[j])
   }
  }
  const base=[[-.01,-.039],[-.01,.484],[.016,.51],[.25,.51],[.28,.48],[.28,-.039]]
  const walls=[0xaaa9a4,bevel,0xc6c2b8,bevel,concrete,0x938e85]
  const colors=[0x888c8a,0xbfc2bf,0xa9acac,0x838786,0x6e7374,0x535959,0x52595d,0x777c7b]
  const tube=(d,h,r)=>colors.map((_,j)=>{
   const angle=(j+.5)*PI/4
   return [d-r*cos(angle),h+r*sin(angle)]
  })
  const upper=tube(.155,1.106,.061),lower=tube(.124,.813,.045)
  // Shadow of the concrete lift and a dark butt joint every two bays.
  function seams(a,b,joint){
   for(const [d,s] of [[-.015,-1],[.285,1]]){
    const strip=(x,y,l,h,c)=>{
     const p=at(x,d,l),q=at(y,d,l),r=at(y,d,h),t=at(x,d,h)
     if(s<0)quad(p,q,r,t,c)
     else quad(p,t,r,q,c)
    }
    if(joint)strip(a,a+.021,.007,.477,0x817f78)
    strip(a+(joint?.021:0),b,.261,.272,0x999893)
   }
  }
  // The curved ribs straddle the tubes. Horizontal sections reduce
  // in depth as they rise, with a narrow flat at the crown.
  function post(v){
   layer('shell')
   const rows=[
    [.498,.024,.237,.091],[.827,.039,.221,.084],
    [1.084,.079,.218,.08],[1.15,.098,.213,.078],[1.178,.127,.184,.068]
   ].map(([h,a,b,r])=>[at(v-r,a,h),at(v+r,a,h),at(v+r,b,h),at(v-r,b,h)])
   for(let j=1;j<rows.length;j++){
    const A=rows[j-1],B=rows[j]
    for(let i=0;i<4;i++){
     const k=(i+1)%4
     quad(A[i],A[k],B[k],B[i],[0x848989,0x61666a,0xa1a39e,0x666e70][i])
    }
   }
   quad(...rows.at(-1),0xb8bab3)
   stats.posts++
  }
  // Full-depth cast end blocks receive both tubes. The concrete rises
  // toward each end post, leaving a bevel where the hand meets the cap.
  function terminal(v,dir){
   layer('shell')
   const stations=[[0,.51],[.19,.51],[1.29,1.194],[1.64,1.194]]
   const sections=stations.map(([dv,h])=>{
    const y=v+dir*dv
    return [[-.01,-.039],[-.01,h-.026],[.016,h],[.25,h],[.28,h-.03],[.28,-.039]].map(([d,z])=>at(y,d,z))
   })
   for(let i=1;i<sections.length;i++){
    const A=sections[i-1],B=sections[i]
    for(let j=0;j<A.length;j++){
     const k=(j+1)%A.length
     if(dir===1)quad(A[j],B[j],B[k],A[k],walls[j])
     else quad(B[j],A[j],A[k],B[k],walls[j])
    }
   }
   for(const [i,s] of [[0,dir],[3,-dir]]){
    const [a,b,c,d,e,f]=sections[i]
    if(s===1){quad(a,b,e,f,concrete);quad(b,c,d,e,bevel)}
    else {quad(f,e,b,a,concrete);quad(e,d,c,b,bevel)}
   }
   stats.returns++
  }
  terminal(first,1)
  terminal(last,-1)
  const cuts=[first+1.64,start,end,last-1.64]
  let bay=0
  for(let t=1;t<cuts.length;t++){
   const A=cuts[t-1],B=cuts[t],n=ceil((B-A)/3.26)
   for(let j=0;j<n;j++,bay++){
    const a=A+(B-A)*j/n,b=A+(B-A)*(j+1)/n
    if(bay)post(a)
    layer('shell')
    const mid=(a+b)*.5
    for(const [x,y] of [[a,mid],[mid,b]]){
     band(x,y,base,walls)
     band(x,y,upper,colors)
     band(x,y,lower,colors)
    }
    layer('detail')
    seams(a,mid,bay%2===0)
    seams(mid,b,false)
    stats.railMetres+=b-a
   }
  }
  // Approaches only. A narrow globe and fluted dark pedestal recall
  // the park-side lights without placing a pole on the open span.
  function lantern(v){
   const [u,y,z]=at(v,.064,.51)
   const dark='#2e3f3e',rim='#52625c'
   const taper=(c,h,r,k,t,n=10)=>disc(c,u,y,z+h,r,k,t,n)
   layer('shell')
   taper(dark,-.046,.164,.45,.124)
   taper(dark,.39,.095,3.39,.054)
   layer('detail')
   taper(rim,.018,.183,.068,.176)
   taper(rim,.39,.137,.1,.108)
   taper(dark,.49,.107,.25,.089)
   taper(rim,3.53,.084,.135,.121)
   taper(dark,3.662,.116,.121,.193)
   taper(rim,3.775,.207,.048,.201)
   taper('light',3.818,.142,.264,.199,12)
   taper('light',4.082,.199,.161,.157,12)
   taper(dark,4.237,.222,.049,.215)
   taper(rim,4.286,.206,.103,.076)
   taper(dark,4.389,.064,.097,.018)
   stats.fixtures++
  }
  // Position at a panel midpoint to avoid a collision post. The
  // upright intersects both rails and seats on the curb.
  for(const [a,b] of [[cuts[0],start],[end,cuts[3]]]){
   const n=ceil((b-a)/3.26)
   lantern(a+(b-a)*(Math.floor(n*.5)+.5)/n)
  }
 }
 layer('detail')
 return stats
}
