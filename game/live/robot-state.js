// RDKの新鮮な観測だけを使う。席・番はゲームが決める。表情で判定・採点はしない。
// 片側の顔が見えた場合のみ首を向ける。通信切れでは中央へ戻る。
export function visibleSeat(data, seat) {
  return (seat === 0 || seat === 1) && !!data?.fresh?.face && data.faces <= 2 &&
    (data.visible?.[seat] === true || data.tracks?.[seat] != null || ["still","moving","open"].includes(data.mouths?.[seat]));
}
export function chooseLook(data, turn, talking, hintSeat, flip=false) {
  const detected = [0,1].filter(i=>visibleSeat(data,i));
  const moving = detected.filter(i=>["moving","open"].includes(data.mouths[i]));
  const seat = detected.includes(hintSeat) ? hintSeat :
    detected.length===1 ? detected[0] :
    detected.includes(turn) ? turn :
    !talking && moving.length===1 ? moving[0] : -1;
  return seat<0 ? "center" : ((seat===0)!==flip ? "left" : "right");
}
export function hintSignal(data, seat, quietMs) {
  return visibleSeat(data,seat) && data.mouths[seat]==="still" &&
    !!data.frown?.[seat] && quietMs>=3000;
}
export function resultCode(winner) { return "w"+(winner===0 || winner===1 ? winner : 2); }
export function scoreCode(totals){return "s"+totals.map(n=>Math.min(999,Math.max(0,Math.trunc(n)||0))).join("-");}
export function penaltyCode(index, loser){return "r"+Math.max(0,Math.min(11,index))+"-"+(loser===0||loser===1?loser:2);}

// 黄色は接続待ち／安全停止、緑は手動で首振りを有効にした状態。
export function robotReady(data) {
  if(data?.output==="wifi-on") return {ready:true, label:"🟢 接続OK・首振りON", hint:"タヌ吉の準備完了！"};
  if(data?.output==="wifi-ready") return {ready:false, label:"🟡 接続済み・首振りOFF", hint:"スタックちゃんの頭を1回タッチ → 緑になったら開始"};
  if(data?.output==="wifi-wait") return {ready:false, label:"🟡 本体の応答待ち", hint:"電源・Wi-Fiを確認。まだゲームを開始しないでね"};
  return {ready:false, label:"⚪ RDKと通信中", hint:"接続を確認しています。少し待ってね"};
}
