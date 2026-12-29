#!/bin/bash
# おうち裁判ロボ：ダブルクリックで、点検から開廷まで。終わるときはこのウィンドウを閉じる
repo=$(cd "$(dirname "$0")/.." && pwd)
keys=~/Developer/rdk-keys
build=~/Developer/courtwifi-build
venv="$HOME/Library/Application Support/HomeCourt/tools/bin/python"
export PATH="$(zsh -lic 'printf "\n%s" "$PATH"' 2>/dev/null | tail -1):$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
say(){ printf '\n▶ %s\n' "$*"; }
fail(){ printf '\n✖ %s\n' "$*"; read -rp "Enter で閉じます" _; exit 1; }
cd "$repo" || fail "リポジトリが見つかりません：$repo"

say "1/6 プログラムの修正を確認"
python3 - <<'PYA' || fail "修正を当てられませんでした（上のメッセージを見てください）"
import re
def edit(p,a,b,mark):
    s=open(p).read()
    if mark in s: return False
    assert s.count(a)==1, p
    open(p,'w').write(s.replace(a,b)); return True
done=[]
p='game/rdk/CourtWifi/CourtWifi.ino'
if edit(p,'  WiFi.mode(WIFI_STA);\n','  WiFi.mode(WIFI_STA);\n#ifdef ARDUINO_ARCH_ESP32\n  WiFi.setSleep(false); // 返事の遅れを減らす\n#endif\n','setSleep(false)'): done.append('Wi-Fi の省電力を切る')
a='''    Serial.println("COURTWIFI-K151-1");
'''
b='''    Serial.println("COURTWIFI-K151-1");
    if(online){ // USB でつないだ Mac にだけ、IP とコードを知らせる
      char msg[64]; int n=snprintf(msg,sizeof msg,"COURTWIFI-ADDR %s ",WiFi.localIP().toString().c_str());
      for(auto b:key) n+=snprintf(msg+n,sizeof msg-n,"%02X",(unsigned)b);
      Serial.println(msg);
    }
'''
if edit(p,a,b,'COURTWIFI-ADDR'): done.append('USB で IP とコードを知らせる')
for f,m in (('game/rdk/wifi_gaze.py','self.sent'),('game/public/app.js','lobbyEyes')):
    assert m in open(f).read(), f+' の修正が入っていません'
print('  修正：', '、'.join(done) if done else '入っています')
PYA

if ! grep -q "tanukichi" game/public/img/robot/.face 2>/dev/null; then
  say "2/6 顔をたぬ吉にする"
  [ -x "$venv" ] || python3 -m venv "$(dirname "$(dirname "$venv")")" || fail "Python の準備に失敗しました"
  "$venv" -m pip -q install Pillow || fail "Pillow を入れられませんでした（ネット接続を確認）"
  "$venv" - <<'PYB' || fail "顔の絵を作れませんでした"
import math, re
from PIL import Image, ImageDraw, ImageFilter
W,H=320,240
def court_bg():
    a=math.radians(100); sx,sy=math.sin(a),-math.cos(a)
    L=abs(W*math.sin(a))+abs(H*math.cos(a))
    red=(0xef,0x1f,0x5b); blue=(0x1a,0x8d,0xf0)
    im=Image.new('RGB',(W,H)); px=im.load()
    cx,cy=W*.5,H*.55
    for y in range(H):
        for x in range(W):
            X,Y=x+.5,y+.5
            t=((X-W/2)*sx+(Y-H/2)*sy)/L+.5
            k=min(1,max(0,(t-.496)/.008))
            c=[red[i]*(1-k)+blue[i]*k for i in range(3)]
            th=(math.degrees(math.atan2(X-cx,-(Y-cy)))-4)%20
            if th<7: c=[v+(255-v)*0.18 for v in c]
            dx=(X%7)-3.5; dy=(Y%7)-3.5; r=math.hypot(dx,dy)
            d=0.168 if r<=1.3 else 0.168*(1.6-r)/0.3 if r<1.6 else 0
            c=[v*(1-d) for v in c]
            px[x,y]=tuple(int(round(v)) for v in c)
    return im
OFF=(-122,-88); BOX=(132,174,210,240)
t=Image.open('game/public/img/bailiff.png').convert('RGBA')
idle=court_bg().convert('RGBA'); idle.paste(t,OFF,t); idle=idle.convert('RGB')
shut=idle.copy(); px=shut.load()
mouthy=lambda p:0.3*p[0]+0.59*p[1]+0.11*p[2]<200 or p[0]-p[1]>35
creamy=lambda p:0.3*p[0]+0.59*p[1]+0.11*p[2]>215 and p[0]-p[1]<30
mask=Image.new('L',idle.size,0); mp=mask.load()
for y in range(BOX[1]+3,BOX[3]):
    xs=[x for x in range(BOX[0],BOX[2]) if mouthy(px[x,y])]
    if not xs: continue
    l=min(xs)-1; r=max(xs)+1
    while l>BOX[0]-12 and not creamy(px[l,y]): l-=1
    while r<BOX[2]+12 and not creamy(px[r,y]): r+=1
    cl=px[l,y]; cr=px[r,y]
    for x in range(l+1,r):
        k=(x-l)/(r-l); px[x,y]=tuple(int(cl[i]*(1-k)+cr[i]*k) for i in range(3)); mp[x,y]=255
soft=shut.filter(ImageFilter.GaussianBlur(3))
shut=Image.composite(soft,shut,mask.filter(ImageFilter.GaussianBlur(2)))
ImageDraw.Draw(shut).arc((150,166,196,192),start=25,end=155,fill=(42,21,18),width=3)
out='game/public/img/robot'
idle.save(out+'/idle.jpg',quality=88); shut.crop(BOX).save(out+'/mouth0.png'); idle.crop(BOX).save(out+'/mouth1.png')
h='game/rdk/CourtWifi/art.h'; s=open(h).read()
for name,f in (('idle','idle.jpg'),('mouth0','mouth0.png'),('mouth1','mouth1.png')):
    body=re.sub(r'((?:\d+,){32})',r'\1\n',','.join(map(str,open(out+'/'+f,'rb').read())))
    s,n=re.subn(r'static const uint8_t art_%s\[\]=\{[^}]*\};'%name,lambda m:'static const uint8_t art_%s[]={%s};'%(name,body),s)
    assert n==1,name
open(h,'w').write(s); open(out+'/.face','w').write('tanukichi\n'); print('  たぬ吉の顔にしました')
PYB
else say "2/6 顔：たぬ吉になっています"; fi

findport(){ ls /dev/cu.usbmodem* /dev/cu.usbserial* /dev/cu.wchusbserial* /dev/cu.SLAB_USBtoUART* 2>/dev/null | head -2; }
# なぜ見えないかを1行で（Espressif 製の USB は idVendor 12346 = 0x303A）
usbwhy(){
  if ioreg -p IOUSB -l -w0 2>/dev/null | grep -q '"idVendor" = 12346'; then
    echo "スタックちゃんは USB に見えていますが、通信口が出ていません。スタックちゃんの電源を一度切って入れ直してください"
  else
    echo "Mac から USB 機器としてスタックちゃんが見えません。充電専用のケーブルか、差し込み口の違い（スタックちゃん本体の USB-C に直接）を確かめてください"
  fi
}
port=$(findport)
if [ -z "$port" ]; then
  say "3/6 USB のスタックちゃんを探しています"
  echo "  $(usbwhy)"
  echo "  ケーブルを替えたり差し直したりすると、そのまま続きます（30秒待ちます）"
  for i in $(seq 1 30); do sleep 1; port=$(findport); [ -n "$port" ] && { echo "  見つかりました：$port"; sleep 2; port=$(findport); break; }; done
fi
[ "$(printf '%s\n' "$port" | grep -c .)" -le 1 ] || fail "USB 機器はスタックちゃん1台だけにしてください：$(echo $port)"
sum=$(cat game/rdk/CourtWifi/*.ino game/rdk/CourtWifi/*.h | shasum | cut -c1-12)
if [ -z "$port" ]; then say "3/6 USB で見つからないので、スタックちゃんの書き換えは省きます（顔は前のまま。今の中身で続けます）"
elif [ "$(cat "$build/flashed" 2>/dev/null)" != "$sum" ]; then
  say "3/6 スタックちゃんを書き換えます（1〜3分。USB を抜かないで）"
  command -v arduino-cli >/dev/null || fail "arduino-cli がありません。前に作った courtwifi.sh build を一度実行してください"
  fqbn=$(cat "$build/fqbn.txt" 2>/dev/null) || fail "ボード設定がありません。courtwifi.sh build を一度実行してください"
  arduino-cli compile --fqbn "$fqbn" --output-dir "$build" game/rdk/CourtWifi >/tmp/court-build.log 2>&1 || { tail -15 /tmp/court-build.log; fail "ビルドに失敗しました"; }
  # 前に開いた court が、同じ USB をまだ読んでいることがある（12/29）。自分の古い読み取りだけ止める
  for p in $(pgrep -f "court-addr.txt" 2>/dev/null); do [ "$p" != "$$" ] && kill "$p" 2>/dev/null; done
  sleep 1
  busy=$(lsof -t "$port" 2>/dev/null | head -3)
  if [ -n "$busy" ]; then
    echo "  USB を別のアプリが使っています：$(ps -o comm= -p $(echo $busy | tr ' ' ',') 2>/dev/null | xargs -n1 basename | sort -u | tr '\n' ' ')"
    echo "  前に開いた court のウィンドウやシリアルモニタを閉じてください。閉じると続きます（30秒待ちます）"
    for i in $(seq 1 30); do sleep 1; [ -z "$(lsof -t "$port" 2>/dev/null)" ] && break; done
  fi
  ok=
  for try in 1 2; do
    arduino-cli upload -p "$port" --fqbn "$fqbn" --input-dir "$build" >/tmp/court-upload.log 2>&1 && { ok=1; break; }
    sleep 3; port=$(findport | head -1)
  done
  if [ -z "$ok" ]; then
    tail -4 /tmp/court-upload.log
    echo
    echo "  自動では書き込みモードに入れませんでした。スタックちゃんの側面のリセットボタンを、緑のランプが点くまで（約3秒）長押ししてください"
    echo "  書き込みモードになれば、そのまま続けます（60秒待ちます）"
    for i in $(seq 1 30); do
      sleep 2; port=$(findport | head -1); [ -n "$port" ] || continue
      arduino-cli upload -p "$port" --fqbn "$fqbn" --input-dir "$build" >/tmp/court-upload.log 2>&1 && { ok=1; break; }
    done
    [ -n "$ok" ] || { tail -8 /tmp/court-upload.log; fail "書き込みに失敗しました。前に開いた court のウィンドウを全部閉じ、USB を挿し直して、もう一度"; }
    echo "  書き込みました。スタックちゃんのリセットボタンを1回だけ短く押してください"
    for i in $(seq 1 20); do sleep 1; port=$(findport | head -1); [ -n "$port" ] && break; done
  fi
  echo "$sum" > "$build/flashed"; echo "  書き込みました"; sleep 3; port=$(findport | head -1)
else say "3/6 スタックちゃん：最新です"; fi

addr=/tmp/court-addr.txt; rm -f "$addr"
reader=
norobot=
if [ -z "$port" ]; then
  say "4/6 スタックちゃんの画面に出ている IP と16桁を入れてください（USB でつなぐと入力は要りません）"
  echo "  スタックちゃんなしで、画面とカメラだけで遊ぶときは、何も入れずに Enter"
  read -rp "IP > " ip
  if [ -z "$ip" ]; then norobot=1; printf 'none none\n' > "$addr"
  else
    read -rp "16桁 > " code
    [[ "$ip" =~ ^[0-9.]+$ && "$code" =~ ^[a-fA-F0-9]{16}$ ]] || fail "IP か16桁を確認してください"
    printf '%s %s\n' "$ip" "$code" > "$addr"
  fi
else
say "4/6 スタックちゃんの IP とコードを USB から読み取り"
python3 - "$port" "$addr" <<'PYC' &
import os,sys,termios,tty,select
fd=os.open(sys.argv[1],os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK); tty.setraw(fd)
c=termios.tcgetattr(fd); c[4:6]=[termios.B115200]*2; termios.tcsetattr(fd,termios.TCSANOW,c)
buf=b''
while True:
    if select.select([fd],[],[],1)[0]:
        try: chunk=os.read(fd,512)
        except OSError: break
        if not chunk: break
        buf+=chunk
        *lines,buf=buf.split(b'\n')
        for l in lines:
            l=l.strip().decode(errors='ignore')
            if l.startswith('COURTWIFI-ADDR '):
                open(sys.argv[2]+'.tmp','w').write(l.split(' ',1)[1]); os.replace(sys.argv[2]+'.tmp',sys.argv[2])
PYC
reader=$!
fi
board=
cleanup(){ kill $reader $board 2>/dev/null; [ -n "$key" ] && ssh "${opts[@]}" "$RDK" 'pkill -f "[c]ourt.launch.py"; pkill -f "[o]bserve.py"' 2>/dev/null; }
trap cleanup EXIT
for i in $(seq 1 40); do [ -s "$addr" ] && break; sleep 1; done
[ -s "$addr" ] || fail "スタックちゃんから IP が届きません。Wi-Fi 設定中なら setup_wifi.py を。そうでなければ電源を入れ直して、もう一度ダブルクリック"
read -r ip code < "$addr"; [ -n "$norobot" ] && echo "  スタックちゃん：なし（Chrome の画面で遊びます）" || echo "  スタックちゃん：$ip"

say "5/6 RDK に接続"
RDK=
for h in 192.168.10.15 192.168.128.10; do nc -z -G 3 "$h" 22 2>/dev/null && { RDK=root@$h; break; }; done
[ -n "$RDK" ] || fail "RDK が見つかりません。RDK の電源と、Mac が同じ Wi-Fi（aterm…）かを確かめて、もう一度ダブルクリック"
base=(-o ConnectTimeout=7 -o ServerAliveInterval=6 -o HostKeyAlias=192.168.128.10 -o UserKnownHostsFile="$keys/known_hosts" -o StrictHostKeyChecking=yes)
key=
for k in "$keys/id_court" ~/.ssh/id_ed25519 ~/.ssh/id_ecdsa ~/.ssh/id_rsa "$keys/id_rdk"; do
  [ -f "$k" ] && ssh "${base[@]}" -o BatchMode=yes -i "$k" "$RDK" true 2>/dev/null && { key=$k; break; }
done
if [ -z "$key" ]; then
  echo "  最初の1回だけ、RDK のパスワードを聞きます（次からは聞きません）"
  [ -f "$keys/id_court" ] || ssh-keygen -q -t ed25519 -N '' -f "$keys/id_court" -C court
  ssh "${base[@]}" "$RDK" 'mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys' < "$keys/id_court.pub" || fail "RDK に鍵を登録できませんでした"
  key=$keys/id_court
  ssh "${base[@]}" -o BatchMode=yes -i "$key" "$RDK" true || fail "鍵での接続を確かめられませんでした"
fi
opts=("${base[@]}" -i "$key"); echo "  RDK：${RDK#*@}（パスワードなし）"

say "6/6 カメラと AI を起動して、ゲームを開きます"
pkill -f "[u]ser-data-dir=$HOME/Developer/court-chrome" 2>/dev/null; pkill -f "[n]ode server.cjs" 2>/dev/null; pkill -f "[1]27.0.0.1:8765:127.0.0.1:8765" 2>/dev/null; sleep 1
ssh "${opts[@]}" "$RDK" 'pkill -f "[c]ourt.launch.py"; pkill -x hobot_usb_cam; pkill -f "[o]bserve.py"; pkill -f "[c]ourt_eyes"; sleep 1; ls /dev/video* >/dev/null 2>&1 || echo NOCAM; pgrep -f "[l]ive_web.py" >/dev/null && echo LIVEWEB' > /tmp/court-pre.txt
grep -q NOCAM /tmp/court-pre.txt && fail "RDK にカメラが見つかりません。USB-A に差し直して、もう一度ダブルクリック"
grep -q LIVEWEB /tmp/court-pre.txt && fail "RDK で別のカメラのプログラムが動いています。RDK を再起動して、もう一度ダブルクリック"
COPYFILE_DISABLE=1 tar -cf - launch scripts/benchmark.py | ssh "${opts[@]}" "$RDK" 'mkdir -p ~/court && tar -xf - -C ~/court'
ssh -tt "${opts[@]}" "$RDK" "bash -c 'source /opt/tros/humble/setup.bash && cd ~/court && exec ros2 launch ./launch/court.launch.py'" </dev/null >/tmp/court-board.log 2>&1 &
board=$!
sleep 8
if [ -n "$norobot" ]; then echo "  開いた Chrome で「ふたりで対戦」を押すと始まります。RDK のカメラは使います。終わるときはこのウィンドウを閉じる"; else echo "  開くのは公開中のおうち裁判そのものです。スタックちゃんの頭を1回タッチして首振りONにしてから、画面でゲームを選んでください。終わるときはこのウィンドウを閉じる"; fi
last=; since=$(date +%s); rm -f /tmp/court-bench.started
gazemode=wifi; [ -n "$norobot" ] && gazemode=off
printf '%s\n%s\n' "$ip" "$code" | RDK_HOST=$RDK RDK_ALIAS=192.168.128.10 RDK_KEY=$key RDK_COURTGAZE=$gazemode RDK_CAMERA_WIDTH=640 caffeinate -dis bash game/rdk/start.sh 2>&1 | while IFS= read -r line; do
  case "$line" in
   *"output wifi-wait"*) s="スタックちゃんの返事待ち";;
   *"output wifi-ready"*) s="スタックちゃんとつながりました。頭をタッチすると開廷";;
   *"output wifi-on"*) s="首振り ON"
     if [ ! -e /tmp/court-bench.started ]; then : > /tmp/court-bench.started; echo "● 対戦中の測定を始めます（60秒。ふたりともカメラに映ってください）"
       ( ssh "${opts[@]}" "$RDK" "bash -c 'source /opt/tros/humble/setup.bash && cd ~/court && python3 scripts/benchmark.py --seconds 60 --label \"during a trial\"'" > /tmp/court-bench.log 2>&1
         mkdir -p evidence/stage3 && ssh "${opts[@]}" "$RDK" 'cd ~/court/evidence/stage3 && tar -cf - *.json' | tar -xf - -C evidence/stage3 && echo "● 測定を保存しました（evidence/stage3）" || echo "● 測定の保存に失敗しました（/tmp/court-bench.log）" ) &
     fi;;
   *"ROS message Hz"*|*password*|*IP*|*16桁*) s=$last;;
   *) echo "  $line"; continue;;
  esac
  case "$line" in *"'body': 0.0"*) s="$s（カメラの映像が届いていません）";; esac
  [ "$s" != "$last" ] && { echo "● $s"; last=$s; since=$(date +%s); told=; }
  case "$s" in スタックちゃんの返事待ち*) ;; *) continue;; esac; [ $(( $(date +%s) - since )) -gt 25 ] && [ -z "$told" ] && { echo "● スタックちゃんの返事がありません。電源を一度切って入れ直すと、このまま続きます（このウィンドウは閉じないで）"; told=1; }
done
read -rp "ゲームが終わりました。Enter で閉じます" _
