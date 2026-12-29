// X で公開中のおうち裁判（ouchi-court 5d9737e、12/17 配信版と同じ）に、外から足すだけのロボット出口。ゲーム本体（app.js）は一行も変えない。
//   入力：RDK X5 のカメラ（127.0.0.1:8765 の /eyes）。左右どちらの席の口が動いているか
//   出力：スタックちゃんの首（話している人を向く）と顔（書記官が話すと口が動く・異議あり・判決の絵・点が入ると笑顔）
// ゲームの様子は、画面の要素と、app.js が残す出来事の記録（window.__events）から読むだけ。
import { connectEyes, takePairing } from "./court-eyes.js";
import { chooseLook, visibleSeat, robotReady } from "./robot-state.js";

const key = takePairing(location, history);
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

// たぬ吉はスタックちゃんの中にいるので、画面には出さない（12/29 本人）
if (key) {
  const css = document.createElement("style");
  css.textContent = `#seat-bailiff{display:none!important} #heroImg[src*="bailiff"]{visibility:hidden}`;
  document.head.appendChild(css);
  // Keep the start screen readable and avoid hiding readiness once it is armed.
  const prep = document.createElement("div");
  prep.id = "robotReady";
  prep.setAttribute("role", "status");
  prep.style.cssText = "max-width:100%;font:600 13px/1.4 system-ui;color:#fff;padding:6px 12px;border:1px solid #d4a52c;border-radius:9px;background:#25201a";
  prep.textContent = "⚪ RDKと通信中";
  document.getElementById("intro")?.insertBefore(prep, document.getElementById("solo"));
  const demo=document.createElement("button");
  demo.id="recordingStart"; demo.type="button"; demo.className="versusBtn display";
  demo.textContent="撮影用：田中・加藤";
  demo.style.cssText="font-size:13px;padding:6px 12px;animation:none";
  demo.onclick=()=>{
    window.__courtRecordNames=["田中","加藤"];
    document.getElementById("open")?.click();
  };
  document.getElementById("intro")?.appendChild(demo);
  const openButton=document.getElementById("open");
  if(openButton) {
    openButton.addEventListener("click",()=>{window.__courtRecordNames=["田中","加藤"];},{capture:true});
    const label=openButton.querySelector("span");
    if(label)label.textContent="🆚 ふたりで対戦（撮影：田中・加藤）";
  }
}
// 首の左右がスタックちゃんの置き方と逆なら、画面で F キーを押すと入れ替わる（覚えておく）
let flip = localStorage.getItem("stack-flip-v2") !== "0";
addEventListener("keydown", (e) => {
  if (e.key !== "f" && e.key !== "F") return;
  if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) return;
  flip = !flip;
  localStorage.setItem("stack-flip-v2", flip ? "1" : "0");
});

if (key) {
  let lastPts = null, look = "center", lookUntil = 0;
  connectEyes(key, (data) => {
    const now = performance.now();
    const talking = !!document.getElementById("hero")?.classList.contains("talk");
    // スタックちゃんの口が動くのは、たぬ吉が話しているときだけ（ポン子やコン太のときは画面の絵が話す）
    const clerk = window.__courtClerkAudio===true && talking;
    // 点が入ったら、スタックちゃんが一瞬にっこり
    const pts = Number(document.getElementById("pts")?.textContent ?? 0);
    if (lastPts !== null && pts > lastPts) flash("smile", 600);
    lastPts = pts;
    // The browser only reads local camera cues; the firmware still requires manual safety arming.
    window.__courtRobotVision = data ? {data, at:now} : null;
    const state = window.__courtRobotState ?? {};
    const seat = state.turn ?? -1;
    // Short detection flicker must not swing the head back and forth. Keep a
    // previously visible target briefly only while camera frames are still fresh.
    const proposed=chooseLook(data,seat,talking,now<hintUntil?hintSeat:-1,flip);
    if (proposed!=="center") { look=proposed; lookUntil=now+300; }
    else if (!data?.fresh?.face || now>=lookUntil || data.faces>2 ||
      (seat===0||seat===1) && look!==((seat===0)!==flip?"left":"right")) look="center";
    const targetSeat = look==="center" ? -1 : ((look==="left")!==flip ? 0 : 1);
    const led = visibleSeat(data,targetSeat) || (targetSeat===seat && targetSeat>=0 &&
      data?.fresh?.face && data.faces<=2 && now<lookUntil);
    const ready = robotReady(data);
    const robot = ready.label;
    const prep = document.getElementById("robotReady");
    if (prep) {
      const title = ready.label + "｜" + ready.hint;
      if (prep.textContent !== title) {
        prep.textContent = title;
        prep.style.borderColor = ready.ready ? "#4bd68b" : "#d4a52c";
      }
    }
    const who = !data?.fresh?.face ? "顔を探しています" : look === "left" ? "左の人を注視" : look === "right" ? "右の人を注視" : `${data.faces ?? 0}人が見えています`;
    badge().textContent = `スタックちゃん：${robot}　／　RDK カメラ：${data?.faces ?? 0}人検出・特徴点${data?.landmarks ?? 0}人 ／ ${who}${flip ? "（左右入れ替え中）" : ""}`;
    const msg = { look, ...(led ? {led:true} : {}) };
    if (data?.shows) msg.show = state.show && now < state.until && /^[srnw]/.test(state.show) ? state.show : clerk ? "t" : state.show && now < state.until ? state.show : show && now < showUntil ? show : "i";
    if (data?.expressions && face && now < faceUntil) msg.face = face;
    return msg;
  });
}
