// Venue-local metres. +X east, +Y south. The west wall of the high bay starts at (0,0).
// The caller selects a detail batch and local frame. No file I/O, global state or collision.
export function shotgunExterior({box}, {canopy=true,bay=true,study=false}={}){
 const ink='#25242b', metal='#443c40', bronze='#bf8a50', ivory='#f1dfbb', wine='#892f3d', glass='#274352', brick='#8c584c', coral='#ee6549'
 const b=(c,x,y,z,w,d,h,a=0)=>box(c,x,y,z,w,d,h,a)
 if(canopy){
  // 9.7 m projection. Keep the centre of the porte-cochere open.
  b(ink,-4.85,6.8,4.56,9.7,7.78,.36)
  for(const [z,h,col] of [[4.31,.13,bronze],[4.79,.21,wine],[4.935,.05,ivory],[5.06,.17,ink]]){
   b(col,-9.72,6.8,z,.16,7.94,h)
   for(const y of [2.89,10.71])b(col,-4.84,y,z,9.8,.14,h)
  }
  for(const y of [3.37,10.23])for(const x of [-9.09,-1.05]){
   b(metal,x,y,2.19,.41,.41,4.38)
   for(const [z,h,w,c]of[[.52,1.04,.72,brick],[1.11,.14,.79,bronze],[4.13,.5,.6,bronze],[4.32,.12,.83,ivory]])b(c,x,y,z,w,w,h)
   for(const dy of [-.15,0,.15])b(bronze,x-.216,y+dy,2.51,.025,.035,2.64)
  }
  for(let i=0;i<24;i++)b(i%2?bronze:'#986543',-9.48+.395*i,6.8,4.33,.35,6.47,.074)
  for(let j=0;j<17;j++)b(ivory,-9.813,3.23+.445*j,4.58,.05,.115,.12)
  for(const y of [4.15,9.45])b(ivory,-4.9,y,4.249,8.32,.093,.088)
 }
 // Faceted southern projection sampled from Denver's 2022 outline.
 const edge=[[-1.39,10.58],[1.16,14],[4.47,15.96],[7.51,16.5],[11.30,15.81],[14.53,13.72],[16.49,11.05]]
 if(bay)for(let i=1;i<edge.length;i++){
  const [x,y]=edge[i-1],[X,Y]=edge[i],a=Math.atan2(Y-y,X-x),L=Math.hypot(X-x,Y-y)
  const p=(c,u,v,z,w,d,h)=>b(c,x+Math.cos(a)*u-Math.sin(a)*v,y+Math.sin(a)*u+Math.cos(a)*v,z,w,d,h,a)
  p(brick,L/2,0,.59,L+.02,.28,1.18)
  p(glass,L/2,0,2.59,L,.08,2.81)
  for(let j=0;j<=4;j++)p(metal,j*L/4,.09,2.55,.084,.14,2.92)
  for(const [z,c,h,d]of[[1.16,bronze,.1,.4],[3.46,metal,.08,.27],[4.27,ink,.62,.48],[4.71,wine,.30,.55],[4.91,ivory,.1,.62],[5.07,metal,.22,.67]])
    p(c,L/2,0,z,L+.17,d,h)
  for(let j=0;j<6;j++)p(coral,(j+.5)*L/6,.27,4.27,.10,.065,.11)
  if(study)for(let j=0;j<12;j++){
   const t=(j+.5)/12,py=y+t*(Y-y)
   b(ink,x+t*(X-x),(py+10.36)/2,4.52,(X-x)/12+.006,py-10.36,.16)
  }
 }
 // Optional backdrop strictly for reviewing proportions. The solid volumes block entry.
 if(study){
  b('#bd9374',12.8,-9.61,2.285,25.6,19.22,4.57)
  b('#a7624b',12.8,5.45,5.485,25.6,10.9,10.97)
  for(const [z,h,c]of[[.42,.84,ink],[5.39,.23,metal],[9.72,.4,wine],[10.2,.13,bronze],[10.91,.32,ink]]){
   b(c,12.8,11,z,25.9,.22,h);b(c,-.12,5.45,z,.24,11.05,h)
  }
  for(let i=0;i<7;i++){
   let x=1.6+i*3.72
   b(ink,x,10.98,7.36,2.85,.12,3.05)
   b(glass,x,11.07,7.32,2.56,.075,2.76)
   for(let j=-1;j<=1;j++)b(bronze,x+j*.64,11.13,7.36,.055,.065,2.78)
   b(bronze,x,11.16,8.29,2.65,.067,.052)
   b(ivory,x,11.15,5.9,3.06,.44,.15)
  }
  for(let i=0;i<6;i++)b(wine,-.08,-17.62+i*3.15,2.275,.17,.46,4.55)
  b(ink,-.153,6.78,2.05,.2,4.05,4.1)
  for(const y of [5.89,7.67]){b(glass,-.28,y,1.74,.09,1.64,3.43);b(bronze,-.36,y,1.44,.09,.97,.066)}
  b(ink,-.24,5.51,7.44,.22,9.66,3.3)
  for(const z of [5.96,8.94])b(bronze,-.383,5.51,z,.055,9.56,.085)
  const glyph={S:[31,16,16,31,1,1,31],H:[17,17,17,31,17,17,17],O:[14,17,17,17,17,17,14],T:[31,4,4,4,4,4,4],G:[15,16,16,23,17,17,15],U:[17,17,17,17,17,17,14],N:[17,25,25,21,19,19,17],W:[17,17,17,21,21,21,10],I:[14,4,4,4,4,4,14],L:[16,16,16,16,16,16,31],E:[31,16,16,30,16,16,31]}
  for(const [row,str]of ['SHOTGUN','WILLIES'].entries())for(let k=0;k<str.length;k++)glyph[str[k]].forEach((bits,j)=>{
   for(let i=0;i<5;i++)if(bits & (16>>i))b(row?ivory:coral,-.413,5.51+(k-3)*1.22+(i-2)*.177,8.11-row*1.38+(3-j)*.166,.085,.168,.159)
   })
 }
 if(study)b(ivory,-.413,8.55,7.24,.085,.117,.295)
 return {edge,projection:9.7,clearHeight:4.205}
}
