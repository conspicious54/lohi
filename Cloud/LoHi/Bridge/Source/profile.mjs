// Metres in the Commons frame. Transverse U increases downstream.
// V increases from Platte to Little Raven. All levels are world Z.
const {min,max,abs}=Math
export const clamp=t=>min(1,max(0,t))
export const ease=t=>clamp(t)**2*(3-2*clamp(t))
export const mix=(a,b,t)=>a+(b-a)*t
// Linear grade with parabolic vertical curves at both ends.
export function run(x,length,r){
 const t=min(max(x,0),length)
 return (t<r?t*t/(2*r):t>length-r?length-r-(length-t)**2/(2*r):t-r/2)/(length-r)
}
export const axis=-146.85,half=9.265,start=296,end=401,soffit=-10.16
export const tie=342-206.377*Math.SQRT1_2,west=205.573*Math.SQRT1_2-291.346
export const first=216,last=462,landing=470
export const center=v=>mix(west,axis,ease((v-tie)/(first-tie)))
export const curb=v=>mix(8.781,7.30,ease((v-tie)/(first-tie)))
// Match the original upper walk where the new sidewalk branches inland.
export const rim=(v,s)=>s>0&&v<first?mix(west+8.781,axis+half,ease((v-209)/7)):center(v)+s*(curb(v)+1.965)
export function crown(v){
 if(v<first)return mix(-14.4685,-14.145,ease((v-tie)/14))
 if(v<start)return mix(-14.145,-9.72,run(v-first,start-first,9))
 if(v<=end)return -9.72
 return mix(-9.72,-14.485,run(v-end,landing-end,8))
}
export const fall=v=>.116*(1-ease((v-459)/11))
export const edge=(v,s)=>[rim(v,s),v,crown(v)]
export const profile={axis,half,start,end,soffit,edge,first,last}
