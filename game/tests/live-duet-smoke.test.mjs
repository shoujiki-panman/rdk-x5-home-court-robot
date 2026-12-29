import vm from "node:vm";
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import * as robot from "../live/robot-state.js";
import { takePairing } from "../live/court-eyes.js";
import * as duel from "../live/duel.js";
import * as names from "../live/names.js";
import {PUNISHMENTS} from "../live/punishments.js";
const dom = new Map(); const appended=[];
const el = ()=>({style:{setProperty(){}},dataset:{},classList:{contains(){return false},add(){},remove(){},toggle(){}},append(v){appended.push(v)},appendChild(){},insertBefore(){},remove(){},removeAttribute(){},setAttribute(){},querySelector:()=>el(),addEventListener(){},getContext(){return {}}});
const get=id=>{if(!dom.has(id))dom.set(id,el());return dom.get(id)};
const context={
 ...robot,...duel,PUNISHMENTS,URL,URLSearchParams,innerWidth:800,location:{search:"",hash:"#court-eyes="+"a".repeat(32),href:"http://test/",pathname:"/"},history:{replaceState(){}},
 performance:{now:()=>1000},window:{},document:{getElementById:get,createElement:el,querySelectorAll:()=>[],querySelector:()=>null,body:el(),head:el(),addEventListener(){}},
 setInterval(){},clearInterval(){},setTimeout(){},clearTimeout(){},requestAnimationFrame(){},addEventListener(){},navigator:{},localStorage:{getItem:()=>null,setItem(){}},crypto:{randomUUID:()=>"synthetic"},
 fetch:async()=>({ok:true,json:async()=>({})}),console,
 Live:class{},Speaker:class{},activate(){},track(){},...names,appended,
 sfx:{coin(){},fanfare(){},tick(){},objection(){},gavel(){},crowd(){}},
};
const script=readFileSync(new URL("../live/app.js",import.meta.url),"utf8").replace(/^import .*$/gm,"");
vm.runInNewContext(script+`
globalThis.testOriginal=()=>{
  duel=new Duel();introSeat=0;parties.splice(0,parties.length,"原告","被告");mode="versus";judged=false;
  const levels=[];beat={level:v=>levels.push(v)};
  duelPlay("田中です");duelPlay("加藤です");
  const names=parties.slice(), before=duel.plays.length;
  duelPlay("冷蔵庫のプリン事件");
  const after=duel.plays.length, topic=$("topicCard").innerHTML;
  lastCalled=0;heardSeat=duelSide("昨日２回呼んだよ");heardTurn="昨日２回呼んだよ";lastCalled=1;commitDuelSpeech();
  const first=duel.totals.slice();
  lastCalled=1;heardSeat=duelSide("今日１回聞いたよ");heardTurn="今日１回聞いたよ";commitDuelSpeech();
  heat(-1);
  for(let n=0;n<4;n++)duelPlay("パス",duel.next);
  const final=duelVerdict({panel:[{title:"気持ち判事",vote:"田中",reason:"理由1"},{title:"ルール判事",vote:"加藤",reason:"理由2"},{title:"仲直り判事",vote:"draw",reason:"理由3"}]},parties);
  return {names,before,after,topic,first,levels,done:duel.done,final,show:window.__courtRobotState.show,score:appended.filter(v=>v.className==="bigScore display").map(v=>v.innerHTML),clean:japaneseDisplay("プリンを食べた привет 안녕")};
};
globalThis.testFilming=()=>{
  duel=new Duel();introSeat=2;recordedNames=["田中","加藤"];parties.splice(0,parties.length,...recordedNames);mode="versus";judged=false;
  const levels=[];beat={level:v=>levels.push(v)};announcedMusicRound=1;heatVal=0;
  heardSeat=0;heardTurn="冷蔵庫のプリンを勝手に食べた事件";commitDuelSpeech();const opening=pendingDuoCue;
  const lines=["昨日、楽しみにしていたプリンを冷蔵庫に置いたのに、勝手に食べられました！","昨日の夜、残っていたので、誰でも食べていいと思いました。","名前が書いてあったのに食べたのはおかしいです","昨日の夜、名前に気づかなかったので食べました","次からは食べる前に聞いてほしいです。楽しみにしていたからです","確かに昨日名前を見ていませんでした。次からは確認するので許してください"];
  const cues=[];
  for(const t of lines){heardSeat=duelSide(t);heardTurn=t;commitDuelSpeech();cues.push(pendingDuoCue);pendingDuoCue="";}
  return {opening,levels,cues,turns:duel.plays.length,totals:duel.totals,done:duel.done};
};`,context);
const r=context.testOriginal();
assert.deepEqual(Array.from(r.names),["田中","加藤"]);assert.equal(r.before,0);assert.equal(r.after,0);assert.match(r.topic,/冷蔵庫のプリン事件/);assert.deepEqual(Array.from(r.first),[20,0]);assert.equal(r.done,true);assert.equal(r.final.panel.length,3);assert.equal(r.final.panel[0].title,"気持ち判事");assert.equal(r.final.panel[1].title,"ルール判事");assert.equal(r.final.panel[2].title,"仲直り判事");
assert.ok(r.levels.includes(.5));assert.equal(r.levels.at(-1),1);assert.ok(r.score.some(v=>v.includes("田中")&&v.includes("+20pt")));assert.ok(r.score.some(v=>v.includes("加藤")&&v.includes("+20pt")));assert.equal(r.clean,"プリンを食べた");
console.log("PASS original gameplay: names and topic unscored; captured answer seat, original visual score, round music, verdict.");
const filmed=context.testFilming();
assert.match(filmed.opening,/３ラウンド勝負/);
assert.equal(filmed.turns,6);assert.equal(filmed.done,true);assert.ok(filmed.totals[0]>0&&filmed.totals[1]>0);
assert.ok(filmed.levels.includes(.5)&&filmed.levels.includes(1));assert.match(filmed.cues[1],/ラウンド2/);assert.match(filmed.cues[3],/最終ラウンド/);
console.log("PASS six scripted, genuinely scored utterances with start cue and BGM phases.");
let callback;
const stackContext={...context,...robot,takePairing,connectEyes:(_,f)=>{callback=f},window:context.window};
const stack=readFileSync(new URL("../live/stack.js",import.meta.url),"utf8").replace(/^import .*$/gm,"");
vm.runInNewContext(stack,stackContext);
const data={faces:2,fresh:{face:true},mouths:["still","still"],tracks:["1","2"],frown:[false,false],output:"wifi-on",shows:true};
context.window.__courtRobotState={turn:1,show:"s20-0",until:2000};
const packet=callback(data);assert.equal(packet.look,"left");assert.equal(packet.led,true);assert.equal(packet.show,"s20-0");
const stale=callback({...data,fresh:{face:false}});assert.equal(stale.look,"center");assert.equal(stale.led,undefined);
console.log("PASS real stack bridge: expected seat/score packet and stale fallback.");

context.window.__courtClerkAudio=true;
get("hero").classList.contains=(s)=>s==="talk";
context.window.__courtRobotState={turn:1};
assert.equal(callback(data).show,"t");
console.log("PASS name introductions consume zero turns; misaddress cannot change the seat; clerk audio sends talking face.");

context.window.__courtRobotState={turn:1,show:"s20-20",until:2000};
assert.equal(callback(data).show,"s20-20");
console.log("PASS score remains visible even while clerk speaking.");

context.window.__courtRobotState={turn:0};
assert.equal(callback({...data,faces:1,visible:[false,true],tracks:[null,"2"],mouths:["unknown","still"]}).look,"left");
console.log("PASS reversed single-face gaze and topic-first flow.");
