// Guest view faces increasing Platte V, so screen right is decreasing U.
// Dimensions, route constraints and reference photos in Review/LoHi/CasaBonita/Arrival.md.
import {readFileSync} from 'node:fs'
import {FontLoader} from '../Bridge/Source/node_modules/three/examples/jsm/loaders/FontLoader.js'

const {sin,cos,PI}=Math, tau=2*PI
const font=new FontLoader().parse(JSON.parse(readFileSync(new URL(
  '../Bridge/Source/node_modules/three/examples/fonts/gentilis_bold.typeface.json',import.meta.url))))
const pink='#fc8996', rouge='#c55469', rose='#f27a8f', ivory='#fff0d6', cream='#ecd3b6',
      dark='#321e27', bronze='#63342a', gold='#f3b451', gilt='#ffda78', iron='#251d28',
      tile='#ac593c', clay='#bd6844', stone='#e7be99', sides=[-1,1]

export function arrival(kit){
 const {T,V,emit,layer}=kit
 const shell=()=>layer('shell'), art=()=>layer('detail')
 const b=(c,x,...rest)=>kit.box(c,-20-x,...rest)
 const round=(c,x,...rest)=>kit.disc(c,-20-x,...rest)
 const orb=(c,x,...rest)=>kit.oval(c,-20-x,...rest)
 const rod=(c,[x,y,z],[u,v,w],r,q=r,n=6)=>kit.pole(c,[-20-x,y,z],[-20-u,v,w],r,q,n)
 const pos=(x,y,z)=>V(-20-x,y,z)
 const sphere=(c,x,y,z,r)=>kit.bud(c,-20-x,y,z,r)
 // Render the raised scrolls and the recessed spandrels in the facade plane.
 function shape(c,points,y,depth){
  const outline=new T.Shape(points.map(([x,z])=>new T.Vector2(x,z)))
  const g=new T.ExtrudeGeometry(outline,{depth,bevelEnabled:false})
  emit(g.rotateY(PI),c,pos(0,y+depth,0))
 }
 function arc(x,z,w,h,n=20,start=0,end=PI){
  return Array.from({length:n+1},(_,i)=>{
   const a=start+(end-start)*i/n
   return [x+w*cos(a),z+h*sin(a)]
  })
 }
 function molding(points,y,r,metal=ivory){
  const path=new T.CatmullRomCurve3(points.map(([x,z])=>V(-x,y,z)))
  emit(new T.TubeGeometry(path,points.length*2,r,6,false),metal,pos(0,0,0))
 }
 // Font faces sit clear of their drop shadows. Cull near-zero serifs before
 // moving to float world coordinates, where they can collapse to one edge.
 function label(str,x,y,z,w,h,color,tilt=0,bow=0){
  const g=new T.ShapeGeometry(font.generateShapes(str,1),3)
  g.computeBoundingBox()
  const size=g.boundingBox.getSize(new T.Vector3())
  g.center().scale(w/size.x,h/size.y,1)
  const p=g.attributes.position, ids=[]
  for(let i=0;i<p.count;i++)p.setY(i,p.getY(i)-bow*((x+p.getX(i))/5.6)**2)
  for(let i=0;i<g.index.count;i+=3){
   const [a,b,c]=g.index.array.subarray(i,i+3)
   const area=(p.getX(b)-p.getX(a))*(p.getY(c)-p.getY(a))-(p.getY(b)-p.getY(a))*(p.getX(c)-p.getX(a))
   if(Math.abs(area)>1e-6)ids.push(a,b,c)
  }
  g.setIndex(ids)
  const dst=kit.batch(0),start=dst.p.length/3
  emit(g.rotateZ(tilt).rotateY(PI),color,pos(x,y,z))
  if(!bow)return
  // Test only the new bowed letters after float32 centimetre packing.
  // Coordinates in the batch are X,Z,Y. Normal and position use the
  // same order, so a correctly oriented face has a positive dot.
  const vec=(i,k)=>Math.fround(dst.p[3*i+k]*100)
  for(let i=start;i<dst.p.length/3;i+=3){
   const edge=j=>new T.Vector3(...[0,1,2].map(k=>vec(i+j,k)-vec(i,k)))
   if(edge(1).cross(edge(2)).dot(new T.Vector3().fromArray(dst.n,3*i))>=0)continue
   // Retain the entire glyph, including the narrow serif triangles.
   for(const [attr,stride] of [[dst.p,3],[dst.n,3],[dst.uv,2],[dst.rgb,3]]){
    for(let k=0;k<stride;k++){
     const a=(i+1)*stride+k,b=a+stride
     const tmp=attr[a];attr[a]=attr[b];attr[b]=tmp
    }
   }
  }
 }
 // Same stair footprint and 9 cm rises as the old threshold. Door leaves
 // swing into the room at V158. The full 3.47 m opening stays clear.
 for(let j=0;j<3;j++){
  const y=156.48+.36*j,z=-.29+j*.09
  shell()
  b(tile,0,y,-.65,6,.38,.72+j*.18)
  art()
  b(stone,0,y-.174,z+.002,6,.032,.008)
  for(let k=-7;k<=7;k++)b(cream,k*.38,y,z+.003,.009,.31,.007)
 }
 shell()
 b(pink,0,158,6.2,3.47,.57,5.6)
 for(const s of sides){
  // Step the right bay back 1.05 m for the basin while keeping the
  // existing booth backs at V159.47 and the original side wall returns.
  if(s===1){
   b(pink,3.77,158,4.5,4.07,.57,9)
   b(pink,9.4,159.05,4.5,7.2,.57,9)
   for(const x of [5.68,12.83])b(pink,x,158.55,4.5,.32,1.54,9)
   b(pink,9.4,158.2,8.04,7.2,1.15,1.55)
  }else b(pink,-7.3675,158,4.5,11.265,.57,9)
  b(bronze,s*1.805,157.65,1.7,.14,.22,3.4)
 }
 art()
 b(dark,0,157.61,3.49,3.74,.17,.18)
 molding(arc(0,3.57,1.8,.41),157.6,.07,bronze)
 for(let k=-4;k<=4;k++){
  const x=k*.36
  b(dark,x,157.62,3.68,.037,.052,.13+.3*cos(k*.36))
 }
 label('FAMILY DINING',0,157.55,4.25,3.07,.28,gilt)
 for(const s of sides){
  const y=s===1?158.76:157.71
  b(rouge,9.47*s,y-.035,.34,6.35,.083,.68)
  b(cream,9.47*s,y-.09,.693,6.41,.133,.087)
  for(const x of [7.56,10.98]){
   b(rouge,s*x,y-.021,3.61,2.03,.08,3.59)
   b(dark,s*x,y-.075,3.64,1.74,.084,3.18)
   for(const t of sides)b(ivory,s*x+t*.9,y-.13,3.61,.12,.14,3.28)
   for(let k=-3;k<=3;k++)b(iron,s*x+.222*k,y-.16,3.62,.037,.075,3.17)
   b(cream,s*x,y-.19,1.94,2.12,.42,.18)
   b(ivory,s*x,y-.14,5.27,2.11,.28,.17)
   shape(ivory,arc(s*x,5.31,1.05,.19,12),y-.28,.25)
   for(const t of [-1,0,1])b(iron,s*x,y-.186,3.61+t*.93,1.78,.065,.044)
  }
  b(ivory,9.57*s,157.54,7.22,6.84,.44,.24)
  b(cream,9.57*s,157.59,8.79,6.84,.32,.21)
  b(ivory,9.57*s,157.64,9.17,6.84,.42,.23)
  for(let k=0;k<14;k++){
   const x=s*(6.48+.47*k)
   b(ivory,x,157.52,8.55,.18,.25,.28)
   round(cream,x,157.58,7.41,.12,.4,.067,7)
   round(ivory,x,157.58,7.81,.07,.29,.155,7)
  }
  // Black scroll lanterns either side of the entrance.
  for(const x of [2.88,9.28]){
   const v=x<4?157.51:y-.21
   b(iron,s*x,v,3.28,.15,.34,.64)
   b('light',s*x,v-.23,3.2,.235,.236,.39)
   for(const t of sides){
    b(iron,s*x,v-.23,3.2+t*.224,.34,.34,.075)
    b(iron,s*x+t*.112,v-.35,3.2,.03,.031,.4)
   }
   round(iron,s*x,v-.23,3.46,.22,.20,.03,4)
  }
 }
 // Broad carriage arch, stepped plinths, coffered underside and chandeliers.
 shell()
 for(const s of sides){
  b(pink,s*5.2,157.155,2.15,1.98,1.215,4.78)
  b(cream,s*5.2,157.173,-.01,2.27,1.35,.88)
  b(ivory,s*5.2,157.164,.52,2.13,1.31,.19)
  b(ivory,s*5.2,157.12,4.4,2.23,1.53,.27)
 }
 const head=arc(0,4.51,4.21,1.09)
 shape(pink,[[6.19,4.51],...head,[-6.19,4.51],[-6.19,8.77],[6.19,8.77]],156.42,1.31)
 art()
 molding(arc(0,4.58,4.52,1.24),156.39,.065)
 for(const s of sides){
  for(const z of [.39,.66,4.19,4.57])b(cream,s*5.2,157.15,z,2.22,1.34,.083)
  for(let i=0;i<3;i++)b(ivory,s*3.99,157.03,8.57+.148*i,4.67+.18*i,1.5+.17*i,.16)
  for(let i=0;i<12;i++)b(cream,s*(1.92+.362*i),156.38,8.31,.195,.34,.33)
  for(const x of [2.14,5.88]){
   b(pink,s*x,156.55,9.24,.57,.51,.69)
   b(ivory,s*x,156.55,9.57,.69,.62,.14)
   orb(gold,s*x,156.55,9.82,.36,.36,.45)
  }
  for(let k=0;k<9;k++){
   const x=s*(2.6+.35*k)
   round(ivory,x,156.55,8.92,.112,.28,.064,7)
   round(ivory,x,156.55,9.2,.064,.3,.16,7)
  }
  b(ivory,s*4.01,156.55,9.53,3.81,.47,.14)
  const x=2.24*s
  rod(iron,[x,157.05,5.39],[x,157.05,3.84],.036)
  round(bronze,x,157.05,3.76,.29,.16,.21,10)
  for(let k=0;k<8;k++){
   const a=tau*k/8,u=x+.49*cos(a),v=157.05+.49*sin(a)
   rod(iron,[x,157.05,3.83],[u,v,3.99],.026)
   round(gold,u,v,3.98,.07,.078,.092,7)
   orb('light',u,v,4.136,.115,.115,.19)
  }
  // Painted ivory outlines around each of the two gold words.
  const outline=[[s*4.43,4.85],[s*5.87,4.85],[s*5.87,7.88],[s*1.69,7.88]]
  for(let j=1;j<outline.length;j++){
   const [a,z]=outline[j-1],[c,h]=outline[j]
   rod(ivory,[a,156.37,z],[c,156.37,h],.052)
  }
  molding(arc(0,7.85,1.68*s,1.97,14,0,-1.03),156.37,.054)
  const word=s===1?'Bonita':'Casa'
  label(word,s*3.7+.039,156.345,7.16,3.72,1.11,bronze,0,.84)
  label(word,s*3.7,156.31,7.22,3.72,1.11,gilt,0,.84)
 }
 const crest=arc(0,8.5,1.67,1.56)
 shape(pink,crest,156.405,1.06)
 molding(crest,156.27,.149)
 for(let i=0;i<12;i++){
  const a=i*PI/6
  label(['XII','I','II','III','IV','V','VI','VII','VIII','IX','X','XI'][i],
   1.21*sin(a),156.33,7.89+1.34*cos(a),[.53,.14,.25,.39,.43,.26,.42,.48,.55,.42,.26,.4][i],.326,iron,-a)
 }
 for(const [x,z] of [[-.87,8.42],[.69,8.34]])rod(iron,[0,156.27,7.89],[x,156.27,z],.057,.027)
 sphere(bronze,0,156.27,7.89,.127)
 orb(gold,0,156.28,9.66,.43,.47,.54)
 label('6715',0,156.34,6.05,.48,.173,dark)
 bellTower()
 fountain()

 function bellTower(){
  const y=159.92
  // Eight-sided drum with cut-through front and rear bell arches.
  const drum=(c,z,w,h)=>emit(new T.CylinderGeometry(w,w,h,8,PI/8),c,pos(0,y,z+h/2))
  const opening=(v,depth)=>{
   shape(pink,[[2.2,14.45],...arc(0,14.45,1.47,1.58),[-2.2,14.45],[-2.2,17.61],[2.2,17.61]],v,depth)
   for(const s of sides)b(pink,1.83*s,v+depth/2,12.27,.74,depth,4.38)
  }
  shell()
  drum(rose,8.75,4.01,1.51)
  opening(156.24,.72)
  opening(162.88,.72)
  for(const s of sides){
   b(rose,3.14*s,y,13.9,1.14,4.45,7.31)
   for(const t of sides)b(pink,2.77*s,y+2.76*t,13.88,2.89,.55,7.32,s*t*PI/4)
  }
  drum(pink,17.43,4.03,.55)
  art()
  for(const z of [17.45,17.7,17.97])drum(ivory,z,4.15+(z-17.45)*.82,.19)
  for(const s of sides){
   const x=1.81*s
   b(cream,x,156.11,12.18,.44,.36,4.49)
   b(ivory,x,155.935,12.18,.22,.08,4.41)
   for(const z of [10.14,14.4])b(ivory,x,156.11,z,.68,.64,.24)
   b(pink,3.06*s,156.98,10.37,1.99,1.35,2.62)
   b(ivory,3.06*s,156.91,11.64,2.13,1.58,.23)
   orb(gilt,3.73*s,156.91,11.94,.32,.32,.46)
   shape(rose,[[s*2.06,11.74],[s*3.74,11.74],[s*2.96,12.13],[s*2.57,12.72],[s*2.32,13.72],[s*2.17,15.83]],156.61,1.15)
   for(let k=0;k<7;k++){
    const a=k*tau/7
    orb(cream,3.06*s+.27*cos(a),156.29,10.74+.27*sin(a),.32,.22,.34)
   }
   orb(gold,3.06*s,156.18,10.74,.33,.16,.33)
   for(let k=0;k<12;k++)sphere('light',s*1.465,156.23,10.72+.301*k,.066)
  }
  molding(arc(0,14.45,1.78,1.89),156.18,.12)
  for(const [x,z] of arc(0,14.45,1.47,1.58,17))sphere('light',x,156.24,z,.066)
  b(ivory,0,156.31,10.31,3.31,1.18,.26)
  b(cream,0,156.31,10.08,2.86,.73,.22)
  for(let i=-7;i<=7;i++)b(iron,i*.197,155.87,10.93,.026,.034,1.06)
  for(const z of [10.54,11.35,11.46])b(iron,0,155.87,z,2.85,.046,.054)
  for(const s of sides)molding(arc(.285*s,11.52,.266,.29,11),155.87,.03,iron)
  molding(arc(0,11.75,.154,.15,11,0,tau),155.87,.034,iron)
  for(const [z,r,r2,h,c] of [[17,.086,.086,.59,iron],[16.45,.35,.22,.58,bronze],
   [16.04,.58,.35,.41,bronze],[15.93,.615,.58,.12,gold],[15.87,.66,.615,.074,bronze]]){
   round(c,0,y,z,r,h,r2,16)
  }
  orb(iron,0,y,15.84,.28,.36,.27)
  orb(ivory,0,155.94,17.41,1.58,.49,1.49)
  orb(rose,0,155.81,17.41,1.27,.42,1.21)
  label('CB',0,155.565,17.4,.84,.52,gilt)
  // Cupola lantern, gold cap and spear-bearing figure.
  drum(rose,18.12,2.22,3.13)
  for(let k=0;k<8;k++){
   const a=k*PI/4, x=2.07*sin(a),v=y-2.07*cos(a)
   b(rouge,x,v,19.68,1.1,.07,2.03,-a)
   const arch=new T.SphereGeometry(1,12,6).scale(.55,.45,.038).rotateY(a)
   emit(arch,rouge,pos(x,v,20.67))
   for(const s of sides)b(cream,x+.62*s*cos(a),v+.62*s*sin(a),19.6,.12,.14,2.24,-a)
   for(const s of sides)for(let j=0;j<7;j++)sphere('light',x+.52*s*cos(a),v+.52*s*sin(a),18.68+j*.32,.055)
   for(const [u,z] of arc(0,20.6,.5,.51,7))sphere('light',x+u*cos(a),v+u*sin(a),z,.055)
   orb(gilt,2.16*sin(a+PI/8),y-2.16*cos(a+PI/8),21.87,.21,.21,.39)
  }
  for(const z of [18.31,21.24,21.56])drum(ivory,z,2.36,.21)
  emit(new T.SphereGeometry(1.98,20,8,0,tau,0,PI/2).scale(1,.75,1),gold,pos(0,y,21.74))
  round(bronze,0,y,23.11,.45,.22,.39)
  for(const s of sides){
   rod(bronze,[.23*s,y+.135*s,23.31],[.1*s,y,24.07],.084,.11)
   rod(gold,[.2*s,y,24.51],[.38*s,y-.074,24.24],.106,.085)
  }
  round(bronze,0,y,23.96,.31,.26,.18,8)
  round(gold,0,y,24.17,.155,.41,.265,8)
  orb(bronze,0,y,24.72,.275,.26,.345)
  for(let k=-3;k<=3;k++)rod(gold,[0,y,24.81],[k*.109,y+.12,25.09-.013*k*k],.047,.038)
  rod(bronze,[.38,y-.074,24.24],[.54,y-.29,24.53],.073)
  rod(iron,[.54,y-.29,23.23],[.54,y-.29,25.44],.027)
  round(gold,.54,y-.29,25.4,.066,.26,.005,6)
  rod(gold,[-.38,y-.08,24.24],[-.38,y-.22,24.24],.41,.37,12)
  orb(bronze,-.38,y-.2,24.24,.5,.22,.5)
 }

 function fountain(){
  const x=8.56,y=157.49
  // Low tiled coping, blue water, three reducing bowls, a little pineapple
  // finial and individual falling rivulets. Keep collision off the spray.
  shell()
  round(stone,x,y,-.74,1.13,1.01,1.155,36)
  round(clay,x,y,.25,.31,2.38,.11,12)
  // Match the loss of usable footing at the overhanging lower bowl.
  round(tile,x,y,1.06,.385,.218,.745,20)
  art()
  round('#3e9cad',x,y,.265,1.09,.045,1.09,36)
  for(let i=0;i<36;i++){
   const a=tau*i/36
   b(i%3?'#264d7d':'#4771a1',x+1.101*sin(a),y-1.101*cos(a),.347,.18,.062,.18,-a)
   b(stone,x+1.107*sin(a),y-1.107*cos(a),.449,.195,.123,.071,-a)
  }
  for(const [z,r,q,h,c] of [[.27,.34,.43,.21,tile],[.48,.43,.265,.235,clay],
    [.714,.27,.25,.261,tile],[2.53,.18,.12,.23,clay],[2.76,.11,.039,.12,tile]]){
   round(c,x,y,z,r,h,q,18)
  }
  for(const [z,r,floor,n] of [[1.31,.779,.317,46],[1.981,.542,1.32,31],[2.547,.314,1.99,19]]){
   for(const [offset,r1,r2,h,c] of [[-.35,.33,.48,.105,tile],[-.245,.48,.94,.156,clay],
    [-.089,.94,1,.087,tile],[-.015,1,.98,.036,clay],[.015,.933,.933,.008,'#70bace']]){
    round(c,x,y,z+offset,r*r1,h,r*r2,24)
   }
   for(let k=0;k<n;k++){
    const a=tau*k/n,spill=.105+.118*(.5+.5*sin(k*9.13))
    const at=t=>[x+(r+spill*t)*cos(a),y+(r+spill*t)*sin(a),z+.012-(z+.012-floor)*t*t]
    const c=['#9dd4dd','#c3e9f4','#71b4c5','#e5f5ef'][k%4]
    for(let j=0;j<3;j++)rod(c,at(j/3),at((j+1)/3),.014-j*.002,.012-j*.002,4)
    const [u,v]=at(1)
    kit.bud(c,-20-u,v,floor,.055,.068,.04+.029*sin(4.44*k))
    if(k%2===0)sphere('light',...at(.2+.52*((k*19)%23)/23),.012)
   }
  }
  // Two small planters sit on the entry side of the plinths.
  for(const s of sides){
   const x=s*3.59
   shell()
   b(cream,x,156.94,-.25,.81,.68,.92)
   art()
   b(stone,x,156.94,.213,.85,.72,.115)
   b(bronze,x,156.94,.273,.72,.56,.044)
   for(let k=0;k<13;k++){
    const a=k*2.41
    rod(k%2?'#436647':'#699473',[x,156.94,.293],[x+.31*cos(a),156.94+.29*sin(a),.73+.21*sin(3.25*k)],.093,.007,5)
   }
  }
 }
}
