import test from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";
import {readFileSync} from "node:fs";
test("the actual live BGM requests the three original tracks, preloads and switches",()=>{
  const plays=[],preloaded=[];
  const track=(_,url)=>({volume:0,loop:false,paused:true,pending:false,preload(){preloaded.push(url);return Promise.resolve()},play(){this.paused=false;plays.push(url);return Promise.resolve()},pause(){this.paused=true}});
  const sandbox={track,setInterval:()=>1,clearInterval(){},setTimeout,console};
  const code=readFileSync(new URL("../live/sfx.js",import.meta.url),"utf8").replace(/^import .+$/m,"").replace("export const sfx","globalThis.sfx");
  vm.runInNewContext(code,sandbox);
  const beat=sandbox.sfx.bgm({},false);
  beat.level(.5);beat.level(1);
  assert.deepEqual(preloaded,["bgm/calm.mp3","bgm/debate.mp3","bgm/hot.mp3"]);
  assert.deepEqual(plays,["bgm/calm.mp3","bgm/debate.mp3","bgm/hot.mp3"]);
  assert.equal(beat.track,"hot");
});
