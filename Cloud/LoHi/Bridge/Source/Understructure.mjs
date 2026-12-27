// D-02-PR-070A. Two main prestressed concrete spans, plus two shorter
// end bays to clear the game's displaced trails. See Understructure.md.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {pathToFileURL} from 'node:url'
import {FontLoader} from 'three/examples/jsm/loaders/FontLoader.js'
const font=new FontLoader().parse(JSON.parse(fs.readFileSync(new URL('./node_modules/three/examples/fonts/helvetiker_bold.typeface.json',import.meta.url),'utf8')))

export function letters(T,text,w,h){
 const glyphs=new T.ShapeGeometry(font.generateShapes(text,.31),3)
 glyphs.computeBoundingBox()
 const size=glyphs.boundingBox.getSize(new T.Vector3())
 return glyphs.center().scale(w/size.x,h/size.y,1)
}

export function understructure({layer,patch,box,pole,emit,T,V},profile){
 const {axis,half,start,end,soffit}=profile
 const {abs,atan,cos,sin,PI,hypot}=Math
 assert(abs(axis+146.85)<.001&&abs(half-9.265)<.001&&start===296&&end===401&&
  abs(soffit+10.16)<.001,'Recheck U offsets, water lanes and both ceilings')
 const shell=()=>layer('shell'),detail=()=>layer('detail')
 const girder=soffit-.86,deep=soffit-1.48
 assert(girder-(-14.15)>3.05)
 const axes=Array.from({length:8},(_,i)=>axis+(i-3.5)*2.28)
 const steel='#445051',trim='#a99e89',chalk='#dfd5bd'
 // Cross-section clockwise in U,Z. Keep the top open at its attachment
 // to the flat deck. The lower flange grows deeper toward the main spans.
 function section(u,v,z){
  const a=soffit
  return [[-.64,a],[-.64,a-.105],[-.126,a-.222],[-.126,z+.295],
   [-.354,z+.18],[-.354,z+.04],[-.308,z],[.308,z],[.354,z+.04],
   [.354,z+.18],[.126,z+.295],[.126,a-.222],[.64,a-.105],[.64,a]]
   .map(([x,h])=>[u+x,v,h])
 }
 const shades=[0x928b7f,0x7d776c,0xa49e90,0xaba494,0xb9b19f,0xa59d8d,0x928e84,
   0xa59d8d,0xb9b19f,0xaba494,0xa49e90,0x7d776c,0x928b7f]
 const rows=[[start,girder],[310.4,girder],[314.7,deep],[377.8,deep],[385.6,girder],[end,girder]]
 shell()
 for(const u of axes){
  let prev
  for(const [v,z] of rows){
   const row=section(u,v,z)
   // Profile here runs down the left, then up the right. V first
   // gives the outward normals and closes on the solid approach blocks.
   if(prev)for(let k=0;k<shades.length;k++)
    patch(prev[k],row[k],row[k+1],prev[k+1],shades[k])
   prev=row
  }
 }
 // Concrete diaphragms lock adjacent webs without a low transverse
 // obstruction across either trail. Leave the light bays unobstructed.
 for(const v of [298.65,329.8,361.1,399.65]){
  const height=v<310||v>386?.38:.8
  for(const u of axes.slice(1))box('#938e82',u-1.14,v,soffit-.205-height/2,2.07,.2,height)
 }
 // Banks have round columns. The twin oval shafts of the central bent
 // follow the game current at D -25, leaving D -30 and D -20 clear.
 // Use a closed shell from below the bed to the underside of the cap.
 function column(u,v,a,long,water,bottom,top){
  const ring=(r,h)=>{
   const pts=[]
   for(const sign of [1,-1])for(let i=0;i<=6;i++){
    const b=(i/6-.5)*PI,x=sign*(long+r*cos(b)),y=sign*r*sin(b)
    pts.push([u+cos(a)*x-sin(a)*y,v+cos(a)*y+sin(a)*x,h])
   }
   return pts
  }
  const bands=water?[[.71,bottom],[.71,-19.32,0x665e53],[.71,-19.03,0x736b60],
   [.71,-18.85,0x837a6b],[.71,-18.80,0x98856b],[.71,top-.68,0x9c968a],
   [.76,top-.61,0x817c72],[.76,top-.51,0xb7ac96],[.91,top,0xa8a193]]:
   [[.53,bottom],[.53,top-.70,0x989488],[.57,top-.62,0x817c72],
    [.57,top-.51,0xb7ac96],[.84,top,0xaba699]]
  let prev
  for(const [r,z,ink] of bands){
   const row=ring(r,z)
   for(let i=0;i<row.length;i++){
    const j=(i+1)%row.length
    // The semicircles have coincident ends only on circular columns.
    if(!long&&i%7===6)continue
    if(prev)patch(prev[i],prev[j],row[j],row[i],ink)
    else patch(row[j],row[i],[u,v,z],[u,v,z],0x756d60)
    if(z===top)patch(row[i],row[j],[u,v,z],[u,v,z],ink)
   }
   prev=row
  }
 }
 const mid=333-.257*axis-25
 for(const v of [316,mid,376.4]){
  const wet=v===mid,a=wet?atan(-.257):0
  const factor=1/cos(a),station=x=>v-(wet?.257*x:0)
  const cap=deep-.157,foot=cap-.81
  shell()
  box('#9e9788',axis,v,cap-.405,17.52*factor,1.91,.81,a)
  for(const x of wet?[-4.49,4.49]:[-6.84,-2.28,2.28,6.84])
   column(axis+x,station(x),a,wet?2.17:0,wet,wet?-22.76:v===316?-17.6:-21,foot)
  detail()
  for(const s of [-1,1]){
   const off=s*.965
   box('#7c766d',axis-off*sin(a),v+off*cos(a),cap-.168,17.49*factor,.034,.055,a)
   box(trim,axis-off*sin(a),v+off*cos(a),cap-.081,17.49*factor,.046,.088,a)
  }
  for(const u of axes){
   const y=station(u-axis)
   shell()
   box('#777166',u,y,deep-.0785,.816,.685,.157)
   detail()
   box(steel,u,y,deep-.069,.846,.698,.074)
   box('#92897b',u,y,deep-.018,.88,.748,.033)
   for(const s of [-1,1])
    box('#847d71',u+s*.153,y,(deep+soffit)/2,.076,.68,1.08)
  }
 }

 // Wall panels and a restrained street plate, readable looking toward
 // either abutment. Keep all offsets between the trail and the wall.
 detail()
 for(const s of [-1,1]){
  const wall=s>0?start:end,Y=d=>wall+s*d
  const z=s>0?-14.32:-14.65
  const W=half*2-.12,w=W/10
  const tone=['#ab9f8d','#a69989','#ada290','#a99c8a','#a59884']
  for(let j=0;j<10;j++){
   const x=axis+(j-4.5)*w
   box(tone[(3*j+1)%5],x,Y(.016),z+1.48,w-.022,.031,3.22)
   for(const h of [.81,2.29])for(const dx of [-.65,.65]){
    const u=x+dx
    pole('#716957',[u,Y(.031),z+h],[u,Y(.042),z+h],.035,.031,7)
   }
  }
  box('#756e65',axis,Y(.04),z+.23,W,.079,.56)
  box('#968978',axis,Y(.047),z+.532,W,.092,.047)
  box('#7d7569',axis,Y(.052),z+3.035,W,.102,.124)
  box('#b7aa96',axis,Y(.078),z+3.12,W,.153,.086)
  const h=z+1.862
  box(steel,axis,Y(.061),h,2.72,.084,.698)
  box('#185654',axis,Y(.102),h,2.654,.038,.629)
  for(const t of [-1,1]){
   box(chalk,axis,Y(.127),h+.277*t,2.594,.013,.024)
   box(chalk,axis+1.287*t,Y(.127),h,.022,.013,.556)
  }
  emit(letters(T,'15TH ST',1.91,.334).rotateY(s>0?0:PI),
   '#f2edda',V(axis,Y(.142),h))
  // The canopy lights use the existing luminous section, no light actors.
  // Run conduits between the beams, including sheet-metal suspension clips.
  for(const k of [-2,0,2]){
   const u=axis+k*2.28,center=s>0?305:392.9
   const conduit=soffit-.164
   const low=Y(.36),high=Y(13.48)
   pole('#717670',[u,low,conduit],[u,high,conduit],.043,.043,8)
   for(const d of [.36,3.7,6.72,11.1,13.48]){
    box(steel,u,Y(d),soffit-.111,.134,.082,.212)
    box('#88837b',u,Y(d),soffit-.213,.166,.106,.038)
   }
   for(const offset of [-1.51,1.51]){
    const y=center+offset
    box(steel,u,y,soffit-.268,.424,1.86,.157)
    box('#979383',u,y,soffit-.346,.409,1.815,.049)
    box('light',u,y,soffit-.379,.312,1.699,.032)
    for(const t of [-1,1])box(steel,u,y+t*.568,soffit-.394,.358,.028,.024)
   }
  }
 }
 return {girders:axes.length,columns:10,main:[316,mid,376.4],lights:12,
  westClearance:girder+14.15,eastClearance:girder+14.50}
}
