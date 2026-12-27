// Venue local metres. East, south, up. No scene or I/O dependency.
export function curvedBay(evidence) {
  const feature=evidence.features['2239740']
  const edge=feature.outline_xy_m.slice(0,29).reverse()
  const H=feature.raw_height*.3048
  if(edge.length!==29||edge[0][0]!==-1.383||edge.at(-1)[0]!==16.5||feature.raw_height!==17)
    throw Error('Recheck the survey ordering before reusing the bay')
  const normal=[],s=[0]
  for(let i=1;i<edge.length;i++){
    const dx=edge[i][0]-edge[i-1][0],dy=edge[i][1]-edge[i-1][1],L=Math.hypot(dx,dy)
    if(!(dx>0&&L>0))throw Error('Wrong survey orientation')
    normal.push([-dy/L,dx/L])
    s.push(s.at(-1)+L)
  }
  const length=s.at(-1)
  const offsets=edge.map((_,k)=>{
    const a=normal[Math.max(k-1,0)],b=normal[Math.min(k,normal.length-1)]
    const d=1+a[0]*b[0]+a[1]*b[1]
    return [(a[0]+b[0])/d,(a[1]+b[1])/d]
  })
  const vertex=(k,r)=>edge[k].map((v,j)=>v+offsets[k][j]*r)
  const interpolate=(d,r)=>{
    let j=s.findIndex(x=>x>=d)
    if(j<=0)return vertex(d<=0?0:edge.length-1,r)
    let t=(d-s[j-1])/(s[j]-s[j-1])
    return vertex(j-1,r).map((a,i)=>a+(vertex(j,r)[i]-a)*t)
  }
  const pieces=[]
  function extrude(group,color,base,z0,z1) {
    const n=base.length
    const twiceArea=base.reduce((a,[x,y],k)=>a+x*base[(k+1)%n][1]-y*base[(k+1)%n][0],0)
    if(!(Math.abs(twiceArea)>1e-8&&z1>z0&&z0>=0&&z1<=H+1e-8))throw Error(group)
    if(twiceArea<0)base=base.slice().reverse()
    const pts=[...base.map(p=>[...p,z0]),...base.map(p=>[...p,z1])]
    const loop=base.map((_,i)=>i)
    const faces=[loop.slice().reverse(),loop.map(i=>i+n)]
    for(const i of loop){const j=(i+1)%n;faces.push([i,j,j+n,i+n])}
    pieces.push({group,color,pts,faces})
  }
  function band(name,color,r0,r1,z0,z1,start=0,end=length){
    const steps=[start,...s.filter(x=>x-start>.0001&&end-x>.0001),end]
    const ring=[...steps.map(d=>interpolate(d,r0)),...steps.reverse().map(d=>interpolate(d,r1))]
    extrude(name,color,ring,z0,z1)
  }
  const brass='#bd8549',shine='#e8bf7d',stone='#8b5447',dark='#27212a',metal='#463a3b',
        coral='#ff7858',wine='#752339',cream='#ffe4b4'
  // Keep the roof line on the observed edge. The glazing setback is an adjustable study assumption.
  extrude('Roof','#3b3940',edge,4.94,H-.048)
  band('Coping',brass,-.23,0,H-.048,H)
  band('Base',dark,-.48,-.21,.01,.2)
  band('Plinth',stone,-.47,-.215,.2,1.04)
  band('Sill',brass,-.5,-.105,1.04,1.14)
  band('Sill',shine,-.4,-.15,1.14,1.17)
  band('Glazing','#203640',-.36,-.294,1.17,3.91)
  band('Transom',metal,-.29,-.145,3.13,3.23)
  band('Transom',brass,-.145,-.12,3.15,3.2)
  band('Crown',dark,-.48,-.12,3.91,4.11)
  band('Crown',wine,-.51,-.08,4.11,4.69)
  band('Crown',metal,-.53,-.065,4.69,4.94)
  for(const [i,z] of [3.965,4.06,4.75,4.86].entries())
    band('Ribbon',i==1||i==2?coral:brass,-.14,-.012,z,z+.038)
  const panels=20,pitch=length/panels
  for(let i=0;i<=panels;i++){
    const a=i*pitch, l=Math.max(0,a-.047), h=Math.min(length,a+.047)
    band('Mullions',i%4===0?brass:metal,-.293,-.125,1.17,3.91,l,h)
    band('Mullions',shine,-.124,-.11,1.2,3.91,Math.max(l,a-.01),Math.min(h,a+.01))
    band('Plinth ribs',metal,-.21,-.14,.2,1.04,l,h)
    if(i===panels)continue
    const u=a+pitch*.5
    band('Upper glass',i%2?'#405867':'#354d5a',-.292,-.28,3.23,3.91,a+.048,a+pitch-.048)
    for(let j=0;j<4;j++){
      const t=a+pitch*(j+.5)/4
      band('Screen',i%4===2?'#6b4c42':'#59433d',-.292,-.27,1.23,3.12,t-.032,t+.032)
    }
    for(let j=0;j<6;j++){
      const t=a+pitch*(j+.5)/6
      band('Dark flutes',j%2?metal:dark,-.08,-.038,4.15,4.65,t-.027,t+.027)
    }
    band('Lamp mounts',brass,-.072,-.02,4.23,4.57,u-.108,u+.108)
    band('Lamp caps',cream,-.02,-.003,4.29,4.51,u-.052,u+.052)
  }
  return {edge,length,H,pieces}
}
