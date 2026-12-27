// All comparisons are horizontal distances in metres. Keep transfer status separate.
function dist(a,b) { return Math.hypot(a[0]-b[0],a[1]-b[1]) }
function positions(p) {
 const d=[0];for(let i=1;i<p.length;i++)d.push(d[i-1]+dist(p[i-1],p[i]))
 return d
}
function along(p,d,s) {
 if(s<=0)return p[0]
 if(s>=d.at(-1))return p.at(-1)
 let lo=0,hi=p.length-1
 while(lo+1<hi){const m=(hi+lo)>>1;if(d[m]<=s)lo=m;else hi=m}
 const t=(s-d[lo])/(d[hi]-d[lo])
 return [p[lo][0]*(1-t)+p[hi][0]*t,p[lo][1]*(1-t)+p[hi][1]*t]
}
function lineIndex(rows) {
 // Bin short segments by midpoint. Split long ones first so a 3x3 search
 // covers the whole 8 m comparison radius even at cell boundaries.
 const cell=20,bins=new Map()
 let count=0
 for (const row of rows){
  for(let i=1;i<row.p.length;i++){
   const a=row.p[i-1],b=row.p[i],n=Math.ceil(dist(a,b)/16)
   if((count+=n)>350000)throw new Error("Route geometry is too large to compare")
   for(let j=0;j<n;j++){
    const u=(b[0]-a[0])/n,v=(b[1]-a[1])/n,x=a[0]+j*u,y=a[1]+j*v
    const key=Math.floor((x+u*.5)/cell)*1000+Math.floor((y+v*.5)/cell)
    if(!bins.has(key))bins.set(key,[])
    const bucket=bins.get(key)
    if(bucket.length>=5000)throw new Error('Too many overlapping lines in one map cell')
    bucket.push([x,y,u,v,1/(u*u+v*v),row])
   }
  }
 }
 return (pt,limit)=>{
  const [X,Y]=pt,ix=Math.floor(X/cell),iy=Math.floor(Y/cell)
  let best=limit*limit,route=null
  for(let i=ix-1;i<=ix+1;i++)for(let j=iy-1;j<=iy+1;j++){
   const bucket=bins.get(i*1000+j);if(!bucket)continue
   for(const [x,y,u,v,r,row] of bucket){
    const dx=X-x,dy=Y-y,t=Math.max(0,Math.min(1,(dx*u+dy*v)*r))
    const d=(dx-t*u)**2+(dy-t*v)**2
    if(d<=best){best=d;route=row}
   }
  }
  return route ? {offset:Math.sqrt(best),route} : null
 }
}
function scoreRoute(p,lookup,tolerance=3) {
 if(!(tolerance>0 && tolerance<=8))throw new RangeError('Distance must be in (0,8]')
 const d=positions(p),len=d.at(-1),n=Math.ceil(len/2)
 if(!(n>0&&n<=10000))throw new RangeError('Choose a route up to 20 km')
 const spans=[],h=len/n
 let near=0
 for(let i=0;i<n;i++){
  const s=(i+.5)*h,mid=along(p,d,s),match=lookup(mid,tolerance)
  if(match)near++
  const last=spans.at(-1)
  if(!last||last.hit!==!!match)spans.push({hit:!!match,from:i*h,to:(i+1)*h})
  else last.to=(i+1)*h
 }
 return {length:len,n,within:near*h,spans}
}
if(typeof module!=='undefined')module.exports={along,positions,lineIndex,scoreRoute}
