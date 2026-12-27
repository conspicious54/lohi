// District coordinates in metres (+X east, +Y south). See Evidence.md.
// Detached geometry only. No access to saved games, loaded scenery or RNG.
import assert from 'node:assert/strict'
export const site = 'NorthwestHorizon:-370.37:-448.40'
export const old = [-380.481,-360.253,-457.724,-439.075]
export const targets = {
  2232:[-373.765,-366.429,-459.623,-443.122],
  2220:[-364.917,-352.446,-459.494,-448.041],
  pair:[-387.065,-374.974,-458.136,-439.504]
}
export function west34(a, ground, selected=Object.keys(targets)){
 const {box:b,layer,emit,T,V,pole,bud}=a
 const shell=()=>layer('shell'),detail=()=>layer('detail')
 const {min,max,sin,cos,atan2,hypot,PI}=Math
 const iron='#243236',basalt='#373d41',zinc='#626d6b',bone='#f1dfbd',oak='#a3673e',
  clay='#9d513c',soot='#483c38',sill='#c9b698',stone='#cabfa9',pine='#49725e',cedar='#975632',
  pale='#dfd5be',ink='#19282e',gold='#cf984c',green='#26463e'
 let seed=2232
 const r=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
 const pick=q=>q[Math.floor(r()*q.length)]
 function front(x,y,z,sign=-1,side=false) {
  const P=(u,d,h)=>side?[x+d*sign,y+u,z+h]:[x+u,y+d*sign,z+h]
  const f=(c,u,d,h,w,t,H)=>b(c,...P(u,d,h),side?t:w,side?w:t,H)
  const line=(c,u,d,h,v,e,k,w)=>pole(c,P(u,d,h),P(v,e,k),w,w,8)
  function window(u,h,w,H,n,trim=iron,period=false){
   const glass=pick(['#416070','#3a5057','#50707a','#425866'])
   f(ink,u,.022,h,w+.13,.078,H+.14)
   f(glass,u,.067,h,w,.02,H)
   for(const k of [-1,1]){
    f(trim,u+k*(w-.055)/2,.093,h,.065,.058,H)
    f(trim,u,.093,h+k*(H-.053)/2,w,.057,.064)
   }
   for(let j=1;j<n;j++)f(trim,u+w*(j/n-.5),.094,h,.036,.052,H-.04)
   f(trim,u,.094,h+H*(period?.018:.23),w,.053,.043)
   f(period?sill:zinc,u,.082,h-H*.5-.055,w+.245,.22,.094)
   if(period){
    f(soot,u,.04,h+H/2+.077,w+.32,.1,.095)
    for(let j=-4;j<=4;j++) f(j===0?bone:pick([clay,'#b45b3e','#894934']),u+j*(w+.29)/9,.07,h+H*.5+.13-.003*j*j,(w+.29)/9-.009,.073,j===0?.245:.176)
   }
  }
  function door(u,h,w,tone,period=false){
   f(ink,u,.024,h+1.125,w+.2,.08,2.25)
   f(tone,u,.072,h+1.1,w,.045,2.2)
   f('#466573',u,.1,h+1.55,w-.225,.018,1.02)
   for(const k of [-1,1]){
    f(period?bone:iron,u+k*(w+.07)/2,.119,h+1.105,.097,.115,2.212)
    f(tone,u+k*(w-.224)/2,.119,h+1.55,.044,.056,1.07)
    if(period)f(pine,u+k*w*.209,.112,h+.554,w*.325,.038,.694)
   }
   f(period?bone:iron,u,.121,h+2.232,w+.21,.108,.103)
   f(tone,u,.111,h+1.68,w-.21,.036,.04)
   f(gold,u+w*.345,.151,h+1,.044,.059,.25)
  }
  function lamp(u,h){
   f(iron,u,.062,h,.178,.162,.363)
   f('light',u,.164,h,.139,.077,.23)
   for(const k of [-1,1])f(iron,u,.124,h+k*.147,.199,.215,.057)
  }
  return {f,window,door,line,lamp,P}
 }
 // Main masses sink into turf. The first and last risers follow the grade.
 const volume=(c,x,y,z,W,D,H)=>{
  shell();b(stone,x,y,z-.32,W+.04,D+.04,1.42)
  b(c,x,y,z+.39+H*.5,W,D,H);detail()
 }
 function entry(x,y,z,w,H=.42,deep=.73){
  const groundAtStep=ground(x,y-deep-.62)+.02
  const delta=z+H-groundAtStep
  const steps=Math.max(1,Math.ceil(delta/.153))
  assert(steps<6&&delta>0,'Review stair fit against the site grade')
  shell();b(stone,x,y-deep*.5,z+H/2-.26,w,deep,H+.52)
  for(let j=1;j<=steps;j++){
   const top=z+H-delta*j/steps,yy=y-deep-.155-.31*(j-1)
   b(stone,x,yy,top-.285,w,.31,.57)
   detail();b('#998d7a',x,yy-.139,top-.032,w+.01,.052,.05);shell()
  }
  detail()
 }
 function hedge(x,y,dx,d,top){
  const n=Math.ceil(dx/.52)
  for(let j=0;j<n;j++){
   const X=x-dx/2+dx*(j+.5)/n,Y=y+.07*(r()-.5),z=ground(X,Y)
   const tone=pick(['#536844','#6f7c4b','#55735b','#797a49'])
   const h=top*(.7+.31*r())
   for(let k=0;k<4;k++) bud(tone,X+.124*sin(k*2.4),Y+.071*cos(k*2.4),z+h*(.32+.18*r()),.179+r()*.074,d*.3,h*.475)
  }
 }
 function house(z){
  const x=-370.097,y=-458.075,back=-443.206,w=6.89,cy=(y+back)/2,d=back-y
  // Main brick cottage and projecting west bay.
  volume('#9a5440',x,cy,z,w,d,3.86)
  volume(clay,x-1.824,y-.741,z,2.45,1.482,3.79)
  const {f,window,door,lamp,line}=front(x,y,z)
  // Masonry bands and selectively picked out headers, all set back from trim.
  function bond(band,l,r,t){
   for(let j=0;j<41;j++){
    const h=.445+j*.091
    if(j%5===0)band('#824838',(l+r)/2,.007,h,r-l,.028,.013)
    for(let i=l+.18+.1*(j%2);i<r-.1;i+=.222)if(pick([0,0,0,0,0,1]))band(pick(['#ad604b','#914834','#ae6045']),i,.009,h,.206,.024,.073)
   }
   band(sill,(l+r)/2,.038,t,r-l+.10,.15,.147)
  }
  bond(f,-.595,w/2,3.683)
  const bay=front(x-1.824,y-1.482,z)
  bond(bay.f,-1.225,1.225,3.754)
  for(const u of [-.526,.526])bay.window(u,1.926,.814,1.937,2,bone,true)
  bay.f(iron,0,-.7,4.227,2.78,1.76,.136)
  for(let j=-3;j<=3;j++)bay.f(bone,j*.359,.049,3.966,.123,.198,.263)
  window(.564,1.936,1.228,1.96,2,bone,true)
  door(2.232,.444,1.02,green,true);lamp(1.50,2.14)
  entry(x+2.232,y,z,1.644,.444,1.24)
  f(basalt,1.376,.758,3.401,4.29,1.725,.151)
  f(bone,1.376,.791,3.285,4.261,1.676,.129)
  for(const u of [-.382,1.231,3.116]){
   f(sill,u,1.281,.513,.31,.31,.577)
   f(bone,u,1.281,1.976,.153,.153,2.389)
   for(const h of [.846,2.885,3.148])f(bone,u,1.281,h,.244,.244,.118)
   line(bone,u,1.281,2.663,u+(u<1.2?.447:-.447),1.281,3.213,.054)
  }
  f(bone,.423,1.281,1.355,1.615,.093,.086)
  for(let i=0;i<9;i++)f(bone,-.256+i*.173,1.281,.897,.045,.045,.841)
  f(stone,.418,.64,.094,1.58,1.396,.69)
  // Solid gable plus continuous pitched shingles. CCW in Three's X,Y plane.
  const slope=2.887/(w/2),rise=4.184+2.887
  const shape=new T.Shape([new T.Vector2(-w/2,4.184),new T.Vector2(w/2,4.184),new T.Vector2(0,rise)])
  shell();emit(new T.ExtrudeGeometry(shape,{depth:d+.022,bevelEnabled:false}),clay,V(x,y-.011,z));detail()
  for(const k of [-1,1]){
   const angle=-k*Math.atan(slope),half=w/2+.255
   const panel=new T.BoxGeometry(half*hypot(1,slope),.159,d+.575).rotateZ(angle)
   emit(panel,basalt,V(x+k*half/2,cy,z+rise+.09-half*slope/2))
   for(let j=1;j<16;j++){
    const u=half*j/16
    emit(new T.BoxGeometry(.048,.029,d+.59).rotateZ(angle),zinc,V(x+k*u,cy,z+rise+.199-u*slope))
   }
   line(bone,0,.272,rise+.063,k*half,.272,rise+.063-half*slope,.098)
   f(zinc,k*half,-d/2,4.023,.104,d+.591,.125)
   f(zinc,k*(w/2-.071),.099,2.129,.085,.102,3.756)
   const side=front(x+k*w/2,cy,z,k,true)
   for(const u of [-4.36,-1.49,2.12,5.13])side.window(u,1.936,1.099,1.885,2,bone,true)
  }
  f(sill,0,.076,4.153,w+.187,.196,.175)
  for(let j=-9;j<=9;j++)f(bone,j*.345,.082,4.304,.183,.171,.129)
  window(0,5.172,1.264,1.269,2,bone,true)
  f(bone,0,.098,6.326,.491,.166,.393)
  for(let j=-1;j<=1;j++)f(soot,0,.182,6.326+j*.088,.329,.025,.036)
  const rear=front(x,back,z,1);rear.door(-1.61,.425,.95,green,true);rear.window(1.38,1.913,1.48,1.839,2,bone,true);rear.window(0,5.2,1.18,1.2,2,bone,true)
  for(let i=0;i<3;i++)rear.f(stone,-1.61,.16+i*.31,.143-i*.139,1.364,.31,.539)
  f(clay,1.954,-4.55,5.754,.616,.692,2.29)
  f(sill,1.954,-4.55,6.906,.704,.779,.146)
  hedge(x-1.795,y-2.068,2.394,.766,.662)
  hedge(x+.273,y-1.86,1.614,.667,.851)
 }
 function town(z){
  const x=-358.682,y=-458.19,w=12.181,d=10.034
  volume('#ccae83',x,y+d/2,z,w,d,5.912)
  // West projection approximates the garage. Keep the door closed.
  volume('#894c36',x-2.634,y-.619,z,6.89,1.238,5.816)
  const p=front(x,y,z),q=front(x-2.634,y-1.238,z)
  q.f(ink,-1.486,.056,1.354,3.31,.154,2.678)
  q.f('#d5bf9f',-1.486,.15,1.299,3.069,.09,2.499)
  for(let j=0;j<5;j++)for(let i=-2;i<3;i++)q.f(j===4?'#435059':'#b29a7a',-1.486+i*.586,.205,.4+j*.459,.527,.03,.307)
  q.window(1.654,1.903,2.081,2.065,3,pale)
  for(const u of [-1.572,1.57])q.window(u,4.789,2.115,1.846,3,pale)
  q.lamp(.275,2.282)
  p.door(2.07,.362,1.17,cedar);p.lamp(3.023,2.265);p.window(4.534,1.87,2.111,1.877,3,pale)
  for(const u of [2.053,4.64])p.window(u,4.79,1.737,1.889,2,pale)
  entry(x+2.07,y,z,1.793,.362,1.098)
  p.f(basalt,2.105,.78,3.083,2.677,1.655,.21)
  for(const u of [1.037,3.169])p.f(soot,u,1.298,1.567,.147,.161,2.986)
  for(const h of [3.32,6.185])q.f(sill,0,.079,h,6.994,.18,.139)
  const roofY=y+d/2-.59;const scale=(9.25-6.31)/5.887
  for(const k of [-1,1]){
   const g=new T.BoxGeometry(w+.508,.177,5.887*hypot(1,scale)).rotateX(k*Math.atan(scale))
   emit(g,'#504940',V(x,roofY+k*5.887/2,z+7.76))
   b('#403738',x,roofY+k*5.854,z+6.229,w+.562,.172,.201)
   const side=front(x+k*w/2,y+d/2,z,k,true)
   for(const u of [-2.61,2.334])for(const h of [1.928,4.772])side.window(u,h,1.672,1.889,2,pale)
  }
  const gable=new T.Shape([new T.Vector2(-5.672,6.099),new T.Vector2(5.672,6.099),new T.Vector2(0,9.207)])
  // Reveal the rake by 25 mm on each end rather than sharing the side wall plane.
  emit(new T.ExtrudeGeometry(gable,{depth:w+.05,bevelEnabled:false}).rotateY(PI/2),'#bda383',V(x-w/2-.025,roofY,z))
  const rear=front(x,y+d,z,1);rear.door(0,.368,1,cedar)
  for(const u of [-4.448,-1.683,1.775,4.443])for(const h of [1.948,4.803])rear.window(u,h,1.766,1.764,2,pale)
  hedge(x+.183,y-1.812,1.501,.687,.758);hedge(x+4.629,y-.726,2.373,.68,.64)
 }
 function duplex(z){
  const x=-381.025
  for(const k of [-1,1]){
   const u=x+k*2.959,frontY=k<0?-456.18:-457.214,d=k<0?15.31:16.53
   const tone=k<0?'#d3ccba':'#9c9b8f'
   volume(tone,u,frontY+d*.5,z,5.918,d,8.98)
   const p=front(u,frontY,z)
   for(let j=0;j<27;j++)p.f(j%4===0?oak:cedar,-1.412*k,.047,3.157+j*.119,2.88,.079,.109)
   p.door(-1.455*k,.356,1.185,oak);p.lamp(-.442*k,2.191)
   entry(u-1.455*k,frontY,z,1.815,.356,1.041)
   p.f(iron,-1.366*k,.669,2.991,2.677,1.464,.189)
   const block=front(u+1.434*k,frontY-.88,z)
   block.f('#453f3c',0,-.482,3.493,2.912,.952,5.976)
   for(const h of [1.894,4.81]){
    block.window(0,h,2.482,2.076,3)
    block.f(iron,0,.071,h+1.144,2.838,.337,.102)
   }
   front(u-1.455*k,frontY-.089,z).window(0,4.802,2.273,2.133,2)
   p.f(iron,0,.079,6.517,5.933,.299,.229)
   p.window(-.31*k,7.934,3.796,2.01,4)
   for(let j=-2;j<=2;j++)p.f(zinc,2.223*k+j*.209,.078,7.927,.069,.194,2.456)
   p.f(iron,0,-d/2,9.427,5.92,d+.322,.189)
   p.f(zinc,0,-d/2,9.667,5.918,d,.318)
   p.f(basalt,0,-d/2,9.827,5.93,d+.089,.051)
   const rear=front(u,frontY+d,z,1);rear.door(.973*k,.352,1.07,oak)
   for(const h of [1.965,4.857,7.953])rear.window(-1.344*k,h,2.31,2.033,3)
   for(const h of [4.857,7.953])rear.window(1.15*k,h,2.123,1.834,2)
   const side=front(u+2.959*k,frontY+d/2,z,k,true)
   for(const h of [1.96,4.822,7.93])for(const j of [-5.014,-1.36,1.733,4.996])side.window(j,h,1.233,1.887,2)
   hedge(u+1.43*k,frontY-1.494,2.562,.833,.795)
  }
 }
 const report=[]
 for(const id of selected){
  const [l,r,n,s]=targets[id],heights=[l,r,(l+r)/2].flatMap(x=>[n,s].map(y=>ground(x,y)))
  assert(heights.every(Number.isFinite)&&max(...heights)-min(...heights)<.8, 'Unexpected or missing grade for '+id)
  const z=max(...heights)
  seed=id==='pair'?2240:Number(id)
  ;({'2232':house,'2220':town,pair:duplex})[id](z)
  report.push({id,base:z,groundRange:[min(...heights),z]})
 }
 detail()
 return report
}
