// X で公開中のおうち裁判（ouchi-court 5d9737e、12/17 配信版と同じ）に、外から足すだけのロボット出口。ゲーム本体（app.js）は一行も変えない。
//   入力：RDK X5 のカメラ（127.0.0.1:8765 の /eyes）。左右どちらの席の口が動いているか
//   出力：スタックちゃんの首（話している人を向く）と顔（書記官が話すと口が動く・異議あり・判決の絵・点が入ると笑顔）
// ゲームの様子は、画面の要素と、app.js が残す出来事の記録（window.__events）から読むだけ。
import { connectEyes } from "./court-eyes.js";
import { PUNISHMENTS } from "./punishments.js";

const key = new URLSearchParams(location.hash.slice(1)).get("court-eyes");
const seen = [];
let face = null, faceUntil = 0, show = null, showUntil = 0, hintSeat = -1, hintUntil = 0;
const put = (s, ms) => { show = s; showUntil = performance.now() + ms; };
const flash = (f, ms = 500) => { face = f; faceUntil = performance.now() + ms; };

// app.js の evt() は window.__events.push を呼ぶ（?debug のときは app.js が自分の配列に置き換える）
if (!new URLSearchParams(location.search).has("debug")) {
  window.__events = { push(e) {
    seen.push(e); if (seen.length > 50) seen.shift();
    if (e.kind === "shout") {
      flash("wow", 700);
      if (/静粛/.test(e.text)) put("q", 2000);
    } else if (e.kind === "stage" && /^lawyer[PD]:/.test(e.text)) {
      // 味方の弁護人が耳打ちするときは、その人のほうを向く
      hintSeat = e.text.startsWith("lawyerP") ? 0 : 1; hintUntil = performance.now() + 5000;
    } else if (e.kind === "stamp" && /勝訴|敗訴|引き分け|和解/.test(e.text)) {
      put(/勝訴/.test(e.text) ? "w0" : /敗訴/.test(e.text) ? "w1" : "w2", 9000);
    } else if (e.kind === "penalty") {
      // 罰ゲームのルーレットとカードを、スタックちゃんの画面にも出す
      const n = PUNISHMENTS.findIndex((p) => p.text === e.text);
      if (n >= 0 && n < 12) put(`r${n}-2`, 9000);
    } else if (e.kind === "result" && /^duo -?\d/.test(e.text)) {
      // ふたりで対戦の結果画面：原告の勝ち=w0、被告の勝ち=w1、引き分け=w2
      const r = Number(e.text.slice(4)); put(r === 0 ? "w0" : r === 1 ? "w1" : "w2", 30000);
    }
  } };
}

function badge() {
  let el = document.getElementById("stackBadge");
  if (!el) {
    el = document.createElement("div");
    el.id = "stackBadge";
    el.style.cssText = "position:fixed;left:8px;bottom:8px;z-index:9999;padding:4px 10px;border-radius:12px;background:rgba(0,0,0,.6);color:#fff;font:12px system-ui;pointer-events:none";
    document.body.appendChild(el);
  }
  return el;
}

// たぬ吉はスタックちゃんの中にいるので、画面には出さない（12/29 本人）
if (key) {
  const css = document.createElement("style");
  css.textContent = `#seat-bailiff{display:none!important} #heroImg[src*="bailiff"]{visibility:hidden}`;
  document.head.appendChild(css);
}
// 首の左右がスタックちゃんの置き方と逆なら、画面で F キーを押すと入れ替わる（覚えておく）
let flip = localStorage.getItem("stack-flip") === "1";
addEventListener("keydown", (e) => {
  if (e.key !== "f" && e.key !== "F") return;
  if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) return;
  flip = !flip;
  localStorage.setItem("stack-flip", flip ? "1" : "");
});

if (key) {
  const thinking = [0, 0];
  let lastPts = null, look = "center", lookUntil = 0;
  connectEyes(key, (data) => {
    const now = performance.now();
    const talking = !!document.getElementById("hero")?.classList.contains("talk");
    // スタックちゃんの口が動くのは、たぬ吉が話しているときだけ（ポン子やコン太のときは画面の絵が話す）
    const clerk = talking && /bailiff/.test(document.getElementById("heroImg")?.src ?? "");
    // 点が入ったら、スタックちゃんが一瞬にっこり
    const pts = Number(document.getElementById("pts")?.textContent ?? 0);
    if (lastPts !== null && pts > lastPts) flash("smile", 600);
    lastPts = pts;
    // カメラで口が動いている席を向く。書記官が話しているときと、両方動いているときは真ん中
    // 12/29：人が見えている側を向く。話している人がいれば、そちらを優先する
    const side = (seat) => (seat === 0) !== flip ? "left" : "right";
    const present = data?.fresh?.face ? [0, 1].filter((i) => data.mouths[i] !== "unknown") : [];
    const moving = present.filter((i) => ["moving", "open"].includes(data.mouths[i]));
    if (moving.length === 1) { look = side(moving[0]); lookUntil = now + 1500; }
    else if (now > lookUntil) look = present.length === 1 ? side(present[0]) : "center";
    if (now < hintUntil && hintSeat >= 0) look = (hintSeat === 0) !== flip ? "left" : "right";
    // 悩んでいそうな顔（RDK が眉の寄りを見た「frown」で、口が止まっている）が2.5秒続いたら、ゲームに知らせる
    for (const i of [0, 1]) {
      thinking[i] = data?.fresh?.face && data.frown?.[i] && data.mouths[i] === "still" && !talking ? thinking[i] || now : 0;
      if (thinking[i] && now - thinking[i] > 2500 && window.__courtHelp?.(i)) thinking[i] = 0;
    }
    const out = data?.output;
    const robot = { "wifi-wait": "返事待ち（電源を入れ直すとつながります）", "wifi-ready": "止まっています（頭をタッチすると戻ります）", "wifi-on": "首振りON" }[out] ?? "つなぎ中";
    const where = present.length === 2 ? "左右に1人ずつ" : present.length === 1 ? `${present[0] === 0 ? "カメラの左" : "カメラの右"}に1人` : "人が見えていません";
    const frowning = [0, 1].filter((i) => data?.frown?.[i]);
    const who = !data ? "RDK とつながっていません" : !data.fresh?.face ? "顔を探しています" : `${where}${moving.length === 1 ? `（${moving[0] === 0 ? "左" : "右"}の人が話し中）` : frowning.length ? `（${frowning[0] === 0 ? "左" : "右"}の人が悩み顔）` : ""}`;
    badge().textContent = `スタックちゃん：${robot}　／　RDK カメラ：${who}${flip ? "（左右入れ替え中）" : ""}`;
    const msg = { look };
    if (data?.shows) msg.show = show && now < showUntil ? show : clerk ? "t" : "i";
    if (data?.expressions && face && now < faceUntil) msg.face = face;
    return msg;
  });
}
