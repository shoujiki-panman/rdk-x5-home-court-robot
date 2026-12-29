import test from "node:test";
import assert from "node:assert/strict";
import {chooseLook,visibleSeat,hintSignal,scoreCode,penaltyCode,resultCode,robotReady} from "../live/robot-state.js";
const data={faces:2,fresh:{face:true},tracks:["1","2"],mouths:["still","still"],frown:[true,false]};
test("turn remains target even when silent or clerk speaking",()=>{
 assert.equal(chooseLook(data,0,true,-1),"left");
 assert.equal(chooseLook(data,1,false,-1),"right");
 assert.equal(chooseLook(data,1,false,0),"left");
 assert.equal(chooseLook(data,0,false,-1,true),"right");
});
test("no stale visual cue: neutral if absent or too many faces",()=>{
 assert.equal(chooseLook({...data,fresh:{face:false}},0,false,-1),"center");
 assert.equal(chooseLook({...data,faces:3},0,false,-1),"center");
 assert.equal(chooseLook(null,0,false,-1),"center");
});
test("observed brow change during speech or before delay never triggers hint",()=>{
 assert.equal(hintSignal(data,0,2999),false);
 assert.equal(hintSignal(data,0,3000),true);
 assert.equal(hintSignal(data,1,3000),false);
 assert.equal(hintSignal({...data,mouths:["moving","still"]},0,5000),false);
 assert.equal(hintSignal({...data,fresh:{face:false}},0,5000),false);
});
test("score, roulette, winner protocol",()=>{
 assert.equal(scoreCode([20,180]),"s20-180");
 assert.equal(scoreCode([1001,0]),"s999-0");
 assert.equal(penaltyCode(11,1),"r11-1");
 assert.equal(resultCode(-1),"w2");
 assert.equal(resultCode(0),"w0");
});
test("ROI only: look toward visible seat but no visual early hint",()=>{
  const roi={faces:1,fresh:{face:true},visible:[false,true],landmarks:0,tracks:[null,null],mouths:["unknown","unknown"],frown:[false,false]};
  assert.equal(chooseLook(roi,1,false,-1),"right");
  assert.equal(hintSignal(roi,1,5000),false);
});

test("original duel accepts the named first speaker, then requires the other",async()=>{
 const {Duel,possibleName}=await import("../live/duel.js");
 assert.equal(possibleName("アオです"),"アオ");
 const duel=new Duel();assert.equal(duel.submit(1,"昨日２回呼んだよ").side,1);
 assert.equal(duel.submit(1,"今朝は時計を見た"),null);
 assert.equal(duel.submit(0,"パス").side,0);
});
test("only confirmed physical arming is green; lost connection resets readiness",()=>{
  assert.equal(robotReady({output:"wifi-on"}).ready,true);
  assert.equal(robotReady({output:"wifi-ready"}).ready,false);
  assert.match(robotReady({output:"wifi-ready"}).hint,/頭を1回タッチ/);
  assert.equal(robotReady({output:"wifi-wait"}).ready,false);
  assert.equal(robotReady(null).ready,false);
});
