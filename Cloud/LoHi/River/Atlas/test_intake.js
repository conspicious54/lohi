'use strict';
const {parseGameFile: parse}=require('./intake.js');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const {test}=require('node:test');
const A='PlatteAtlas.html', W='PlatteWalks.json', C='Commons.paths', B='BikeLanes.inl';
const fixtures=[{id:'Example',kind:'new',name:'Synthetic path',p:[[0,2],[3,5]],verified:true},
 {id:'Inspect',kind:'review',p:[[1,2],[2,5]],verified:true},
 {id:'Second',kind:'park',p:[[1,2],[2,5]],verified:'true'}];
const page=rows=>'<script>globalThis.intakeTestExecuted=true;</script><script type="application/json" id="data">'+JSON.stringify({routes:rows})+'</script>';
test('HTML remains inert. Reference routes drop out and only literal true transfers',()=>{
 const rows=parse(A,page(fixtures));
 assert.equal(globalThis.intakeTestExecuted,undefined);
 assert.deepEqual(rows,[{id:'Example',kind:'walk',name:'Synthetic path',p:[[0,2],[3,5]],verified:true},
 {id:'Second',kind:'park',name:'Second',p:[[1,2],[2,5]],verified:false}]);
});
test('plain script works without DOM, CommonJS, network or browser APIs',()=>{
 const sandbox={TextEncoder};
 vm.runInNewContext(fs.readFileSync(require.resolve('./intake.js'),'utf8'),sandbox);
 const parsed=sandbox.parseGameFile(A,page(fixtures).replace('type="application/json" id="data"', 'id="data" type="application/json"'));
 assert.equal(parsed.length,2);
});
test('HUD offsets clamp the bank at negative U and convert to district metres',()=>{
 const path=parse(W,'{"Example":[[-200,5],[0,0],[50,-1]]}')[0];
 const expected=[[-200,379.12],[0,333],[50,319.15]];
 for (let i=0;i<3;i++){
   const [u,v]=expected[i], [x,y]=path.p[i];
   assert.ok(Math.abs(x-(.402+(u+v)/Math.sqrt(2)))<1e-8);
   assert.ok(Math.abs(y-(205.975+(v-u)/Math.sqrt(2)))<1e-8);
 }
 assert.equal(path.verified,false);
});
test('path triplets use centimetres and preserve row numbers',()=>{
 const rows=parse(C,'\ufeff10,200,-50;20,300,-51;\r\n0,1,2;3,4,5');
 assert.deepEqual(rows[0].p,[[.1,2],[.2,3]]);
 assert.equal(rows[1].id,'Commons2');
});
test('bike rows keep the lane groups and use V directly',()=>{
 const rows=parse(B,'// A\n{0,0,0,-2},\n{0,1.0,0,-2},\n// B\n{2,1,2,3},\n{2,3,4,5},');
 assert.equal(rows.length,2);
 assert.deepEqual(rows[0].p[0],[.402,205.975]);
 assert.equal(rows[1].kind,'bike');
});
test('recorded targets remain separate and retain each return',()=>{
 for(const name of ['PlatteGroveWalk.txt','PlatteFlowFinal.txt','PlatteFlowCross.txt']){
  const rows=parse(name,'A 1 2 3\nA 2 3 4\nA 1 2 3\nB 5 6 7\nB 8 9 0');
  assert.equal(rows.length,2);
  assert.deepEqual(rows[0].p,[[1,2],[2,3],[1,2]]);
  assert.equal(rows[0].kind,'target');
  assert.equal(rows[0].verified,false);
 }
});
test('malformed, excessive, executable, ambiguous or unknown files fail closed',()=>{
 for(const [file,txt] of [
  [A,page(fixtures)+page(fixtures)], [A,page([fixtures[1]])], [A,page([fixtures[0],fixtures[0]])],
  [A,page([{...fixtures[0],name:'<img>'}])], [A,'<script>throw Error(42)</script>'],
  [A,page([{...fixtures[0],p:[[0,1],[2,Infinity]]}])], [C,'1,2;3,4;'], [C,'1,2,3;1,2,3;'],
  [W,'{"__proto__":[[1,2],[3,4]]}'], [W,'{"A":[[1e309,0],[0,0]]}'], [W,'{"A":[[1,"2"],[0,0]]}'],
  [W,'x'.repeat(4194305)],[B,'{1,2,3,NaN},'],[B,'alert(1);'],[B,'{1,2,3,0},\n{1,2,99999,0},'],
  ['PlatteRides.json','{}'],['log.txt','header'],['PlatteGroveWalk.txt','A 1 2\nA 2 3']
 ]) assert.throws(()=>parse(file,txt));
});
