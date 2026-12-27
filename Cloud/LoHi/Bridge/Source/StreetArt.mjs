import * as T from 'three'
export function streetArt(){
const solid=0,lamp=1
const groups=new Map()
let zone='Lawn'
function batch(id){
 if(!groups.has(zone))groups.set(zone,new Map())
 const map=groups.get(zone)
 if(!map.has(id))map.set(id,{p:[],n:[],uv:[],rgb:[]})
 return map.get(id)
}
let ox=-65,oz=-65,oy=0,yaw=135
const V=(x,y,z)=>new T.Vector3(x,z,y)
function emit(geom,color,p,rot=new T.Quaternion()){
 const g=geom.index?geom.toNonIndexed():geom
 const turn=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),-yaw*Math.PI/180)
 g.applyQuaternion(rot).translate(...p.toArray()).applyQuaternion(turn).translate(ox,oy,oz)
 const {position,normal,uv}=g.attributes
 const dst=batch(color==='light'?lamp:typeof color==='number'?color:solid)
 dst.p.push(...position.array);dst.n.push(...normal.array);dst.uv.push(...uv.array)
 if(dst===groups.get(zone).get(solid)){
  const rgb=new T.Color(color).toArray()
  for(let i=0;i<position.count;i++)dst.rgb.push(...rgb)
 }
}
const box=(col,x,y,z,a,b,h,ang=0)=>emit(new T.BoxGeometry(a,h,b),col,V(x,y,z),new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),-ang))
function pole(col,a,b,r,r2=r,sides=10){
 const p=V(...a),q=V(...b),dir=q.clone().sub(p)
 emit(new T.CylinderGeometry(r2,r,dir.length(),sides),col,p.lerp(q,.5),new T.Quaternion().setFromUnitVectors(V(0,0,1),dir.normalize()))
}
function bud(col,x,y,z,a,b=a,h=a){emit(new T.IcosahedronGeometry(1,0).scale(a,h,b),col,V(x,y,z))}
function frame(key,x=0,y=0,z=0,a=0){zone=key;ox=x;oz=y;oy=z;yaw=a}
return {box,pole,bud,emit,V,frame,T,batch}
}
