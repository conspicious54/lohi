// Join the existing Little Raven strip at its first row, U -66.
// Guide stations follow the city street centre, with end tangents
// adjusted for the turn and the installed park grid.
import {letters} from './Understructure.mjs'
import {axis,landing,mix,ease} from './profile.mjs'
const throat=axis+10.30, left=axis-7.30
const knots=[[throat,478,0],[-125.548,479.634,.083],[-100.493,481.606,.152],
             [-82.518,487.581,.178],[-66,486.962,-.257]]
export function ravenAxis(u){
 for(let j=1;j<knots.length;j++){
  const [a,v,s]=knots[j-1],[b,w,r]=knots[j]
  if(u<=b){
   const t=(u-a)/(b-a)
   return mix(v,w,ease(t))+(b-a)*t*(1-t)*(s*(1-t)-r*t)
  }
 }
 return 470-.257*u
}
const level=-14.485,walk=0xc9bca9,edge=0x968c7c,white=0xe7e4d8
export function raven({layer,road,patch,disc,pole,box,T,emit,V}){
 const p=(u,v,h=0)=>[u,v,level+h]
 const down=([x,y])=>[x,y,-15.17]
 const slab=(a,b,c,d)=>patch(a,b,c,d,walk)
 const outer=(a,b)=>patch(a,down(a),down(b),b,edge)
 layer('shell')
 // A splayed entry at the inside corner. Both crossings and all
 // four landings are flush. Keep the far walk inside the park field.
 const apron=throat-1.035
 road(p(left,landing),p(axis,landing),p(left,473),p(left,473))
 road(p(axis,landing),p(throat-3,landing),p(throat,473),p(left,473))
 road(p(left,473),p(throat,473),p(throat,483),p(left,483))
 slab(p(throat-3,470),p(apron,470),p(throat,470),p(throat,473))
 outer(p(apron,470),p(throat,470))
 for(const [a,b] of [[470,473],[473,483]])
  slab(p(left-1.965,a),p(left,a),p(left,b),p(left-1.965,b))
 outer(p(left-1.965,483),p(left-1.965,470))
 const back=u=>p(u,486,.085)
 slab(p(left-1.965,483),p(left,483),back(left-1.965),back(left-1.965))
 slab(p(left,483),p(throat,483),back(throat),back(left-1.965))
 outer(back(left-1.965),p(left-1.965,483))
 outer(back(throat),back(left-1.965))
 layer('detail')
 const paint=(x,X,y,Y,c=white,h=.013)=>patch(p(x,y,h),p(X,y,h),p(X,Y,h),p(x,Y,h),c)
 for(let i=0;i<18;i++)paint(left+.21+.81*i,left+.61+.81*i,470.18,472.72)
 paint(axis-6.85,axis-.12,468.08,468.46,white,.018)
 for(let u=left-1.6;u<throat;u+=2)
  patch(p(u,483,.008),p(u+.019,483,.008),p(u+.019,486,.093),p(u,486,.093),0x877969)
 for(let v=470.8;v<483;v+=1.9)paint(left-1.965,left,v,v+.022,0x897b6a)
 paint(left-.41,left-.061,470.2,472.7,0xb66a47)
 paint(left-.18,left,473,483,0xe0d4bf)
 // End of the modeled avenue. A dashed turning guide carries the
 // turn towards the existing Little Raven roadway in the park.
 for(let i=0;i<10;i++){
  const guide=(r,t)=>p(axis+15-r*Math.cos(t),463+r*Math.sin(t),.015)
  const a=.65+i*.092,b=a+.042
  patch(guide(15.06,a),guide(14.94,a),guide(14.94,b),guide(15.06,b),0xd8ac5d)
 }
 // Twin walks with curb reveals. Ramp down at the painted crossing,
 // and feather to the render-only street over Commons at the other end.
 const base=u=>level+.163*ease((u+112)/26)+.067*ease((u+86)/14)-.026*ease((u+72)/6)
 const rise=u=>.093*ease((u+132.7)/2.5)-.071*ease((u+71)/5)
 const floor=(u,d,h=0)=>[u,ravenAxis(u)+d,base(u)+h]
 // At U -66 Commons has a physical lawn under decorative paving.
 // Let the running surface descend to that lawn, while matching the
 // visible skins individually. Leave a 3 mm tolerance for triangulation.
 const join=u=>ease((u+72)/6)
 const tire=(u,d)=>floor(u,d,-.021*join(u))
 const station=[throat,...Array.from({length:71},(_,i)=>i-136)]
 for(let i=1;i<station.length;i++){
  const a=station[i-1],b=station[i]
  road(tire(a,-5),tire(b,-5),tire(b,5),tire(a,5))
  layer('detail')
  if(a>=-72)patch(floor(a,-5,.002),floor(b,-5,.002),floor(b,5,.002),floor(a,5,.002),0x555554)
  const stripe=(x,X,d,D,h,c)=>{
   const pt=(f,k)=>floor(mix(a,b,f),k,h).map((l,j)=>j===1?k+mix(ravenAxis(a),ravenAxis(b),f):l)
   patch(pt(x,d),pt(X,d),pt(X,D),pt(x,D),c)
  }
  const cross=a>=-136&&a< -133
  if(cross)for(let j=0;j<12;j++)stripe(0,1,-4.75+j*.804,-4.34+j*.804,.016,white)
  if(a%3===0&&a>=-129)stripe(0,.63,-.037,.037,.013,0xc4a668)
  for(const s of [-1,1]){
   const split=s>0?.8:2/4.39
   const pavement=(u,t,h=0,contact=false)=>{
    const wide=3+(s>0?7:1.39)*ease((u+81)/15)
    const bevel=s>0?.085*t*(1-ease((u-throat)/5)):0
    const outerDrop=s>0 ? .0235*Math.max(0,10*t-8)
     : .02115*Math.max(0,4.39*t-2)+.0264*Math.max(0,4.39*t-4)
    const endDrop=contact ? .043+outerDrop : t*(s>0?.042:.056)
    return floor(u,s*(5+wide*t),rise(u)+bevel+h-join(u)*endDrop)
   }
   const quad=(A,B,C,D,c)=>s>0?patch(A,B,C,D,c):patch(D,C,B,A,c)
   const A=pavement(a,0),B=pavement(b,0),C=pavement(b,1),D=pavement(a,1)
   const tone=a%4===0?0xc7bbae:0xcec1ad
   layer('shell')
   if(a>=-72){
    const support=(u,t)=>pavement(u,t,0,true)
    for(const [l,r] of s>0?[[0,split],[split,1]]:[[0,split],[split,4/4.39],[4/4.39,1]])
     quad(support(a,l),support(b,l),support(b,r),support(a,r),tone)
    quad(tire(a,s*5),tire(b,s*5),support(b,0),support(a,0),edge)
    layer('detail')
   }
   quad(A,B,C,D,tone)
   quad(floor(a,s*5),floor(b,s*5),B,A,edge)
   layer('shell')
   quad(D,C,down(C),down(D),edge)
   layer('detail')
   quad(pavement(a,0,.006),pavement(b,0,.006),pavement(b,.067,.006),pavement(a,.067,.006),0xe1d1b9)
   if(a%2===0){
    const lerp=(A,B)=>A.map((x,k)=>mix(x,B[k],.021))
    const w=t=>pavement(a,t,.011),e=t=>pavement(b,t,.011)
    quad(w(.067),lerp(w(.067),e(.067)),lerp(w(1),e(1)),w(1),0x82766a)
   }
   if(cross)stripe(0,1,s*5.11-.18,s*5.11+.18,.02,0xb66a47)
   if(a>=-132){
    stripe(0,1,s*4.78-.22,s*4.78+.22,.006,0x87847f)
    stripe(0,1,s*2.605-.035,s*2.605+.035,.012,0xb6b4a9)
    if(a%7===0)stripe(0,.068,s*3.65-1.04,s*3.65+1.04,.014,0xb6b4a9)
   }
  }
 }
 // Paired street blades at the back of the landing. Keep the pole
 // out of the crosswalk and the sightline over the bridge crest.
 const post=axis+4.55,far=485.62,root=level+.068
 layer('shell')
 disc('#606b6d',post,far,root-.10,.042,3.65,.028)
 layer('detail')
 disc('#566262',post,far,root-.01,.079,.18,.061)
 disc('#82918e',post,far,root+3.545,.047,.054,.021)
 for(const [label,w,z,turn] of [['LITTLE RAVEN ST',2.31,3.302,0],['15TH ST',1.37,2.876,Math.PI/2]]){
  box('#dbdfd1',post,far,root+z,w,.061,.35,turn)
  box('#1e5754',post,far,root+z,w-.033,.072,.318,turn)
  for(const a of [turn,turn+Math.PI])
   emit(letters(T,label,w-.196,.225).rotateY(-a),'#faf6e8',
        V(post-.041*Math.sin(a),far+.041*Math.cos(a),root+z))
 }
 // Continue the existing Little Raven lamp rhythm, clear of the corner.
 for(const x of [-126,-108,-90,-72]){
  const [,v,z]=floor(x,-7.58,rise(x))
  const iron='#2c3c3c'
  layer('shell')
  disc(iron,x,v,z-.02,.096,5.75,.063,8)
  layer('detail')
  disc(iron,x,v,z,.195,.53,.126,8)
  pole(iron,[x,v,z+5.64],[x+.31,v+2.53,z+6.04],.063,.045)
  disc(iron,x+.31,v+2.53,z+5.918,.315,.16,.081,10)
  disc('light',x+.31,v+2.53,z+5.891,.223,.028)
  for(const s of [-1,1]){
   const xx=x+s*.45
   box(s>0?'#2c6264':'#b06a38',xx,v,z+4.216,.685,.062,1.885)
   for(let j=0;j<4;j++)box('#edddb9',xx,v-.038,z+3.675+.192*j,.051+.118*j,.041,.061)
  }
 }
 return {stations:station.length,throat,join:knots.at(-1)}
}
