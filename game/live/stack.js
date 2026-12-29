// 公開中のおうち裁判（12/17 配信版）に、外から足すだけのロボット出口。ゲーム本体（app.js）は一行も変えない。
//   入力：RDK X5 のカメラ（127.0.0.1:8765 の /eyes）。左右どちらの席の口が動いているか
//   出力：スタックちゃんの首（話している人を向く）と顔（書記官が話すと口が動く・異議あり・判決の絵・点が入ると笑顔）
// ゲームの様子は、画面の要素と、app.js が残す出来事の記録（window.__events）から読むだけ。
import { connectEyes } from "./court-eyes.js";

const key = new URLSearchParams(location.hash.slice(1)).get("court-eyes");
const seen = [];
let face = null, faceUntil = 0, show = null, showUntil = 0;
const put = (s, ms) => { show = s; showUntil = performance.now() + ms; };
const flash = (f, ms = 500) => { face = f; faceUntil = performance.now() + ms; };

// app.js の evt() は window.__events.push を呼ぶ（?debug のときは app.js が自分の配列に置き換える）
if (!new URLSearchParams(location.search).has("debug")) {
  window.__events = { push(e) {
    seen.push(e); if (seen.length > 50) seen.shift();
    if (e.kind === "shout") {
      flash("wow", 700);
      if (/静粛/.test(e.text)) put("q", 2000);
    } else if (e.kind === "stamp") {
      put(/勝訴/.test(e.text) ? "w0" : /敗訴/.test(e.text) ? "w1" : "w2", 9000);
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

if (key) {
  let lastPts = null, look = "center", lookUntil = 0;
  connectEyes(key, (data) => {
    const now = performance.now();
    const talking = !!document.getElementById("hero")?.classList.contains("talk");
    // 点が入ったら、スタックちゃんが一瞬にっこり
    const pts = Number(document.getElementById("pts")?.textContent ?? 0);
    if (lastPts !== null && pts > lastPts) flash("smile", 600);
    lastPts = pts;
    // カメラで口が動いている席を向く。書記官が話しているときと、両方動いているときは真ん中
    if (data?.fresh?.face && !talking) {
      const moving = [0, 1].filter((i) => ["moving", "open"].includes(data.mouths[i]));
      if (moving.length === 1) { look = moving[0] === 0 ? "left" : "right"; lookUntil = now + 1200; }
    }
    if (talking || now > lookUntil) look = "center";
    const out = data?.output;
    const robot = { "wifi-wait": "返事待ち（電源を入れ直すとつながります）", "wifi-ready": "頭をタッチすると首振りON", "wifi-on": "首振りON" }[out] ?? "つなぎ中";
    const who = !data?.fresh?.face ? "顔を探しています" : look === "left" ? "左の人が話しています" : look === "right" ? "右の人が話しています" : `${data.faces ?? 0}人が見えています`;
    badge().textContent = `スタックちゃん：${robot}　／　RDK カメラ：${who}`;
    const msg = { look };
    if (data?.shows) msg.show = show && now < showUntil ? show : talking ? "t" : "i";
    if (data?.expressions && face && now < faceUntil) msg.face = face;
    return msg;
  });
}
