#!/bin/bash
# スタックちゃんと RDK のつながりだけを点検する（ゲームは開かない）。結果はこの画面に日本語で出る
repo=$(cd "$(dirname "$0")/.." && pwd); cd "$repo" || exit 1
keys=~/Developer/rdk-keys
say(){ printf '\n▶ %s\n' "$*"; }
done_(){ printf '\n%s\n' "$*"; read -rp "Enter で閉じます" _; exit 0; }
pkill -f "[c]ourt-addr.txt" 2>/dev/null; sleep 1
say "1/3 USB のスタックちゃん"
port=$(ls /dev/cu.usbmodem* /dev/cu.usbserial* 2>/dev/null | head -1)
[ -n "$port" ] || done_ "判定：USB でスタックちゃんが見えません。データ用のケーブルでつないで、もう一度"
log=/tmp/court-check-serial.txt; : > "$log"
python3 - "$port" "$log" <<'PY' &
import os,sys,termios,tty,select,time
fd=os.open(sys.argv[1],os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK); tty.setraw(fd)
c=termios.tcgetattr(fd); c[4:6]=[termios.B115200]*2; termios.tcsetattr(fd,termios.TCSANOW,c)
out=open(sys.argv[2],'a'); end=time.time()+12
while time.time()<end:
    if select.select([fd],[],[],.5)[0]:
        try: d=os.read(fd,512)
        except OSError: break
        out.write(d.decode(errors='ignore')); out.flush()
PY
for i in $(seq 1 12); do grep -q "COURTWIFI-ADDR" "$log" && break; sleep 1; done
if ! grep -q "COURTWIFI" "$log"; then done_ "判定：スタックちゃんの中身が動いていません（USB から何も届かない）。リセットボタンを1回短く押して、court をもう一度"; fi
line=$(grep -a "COURTWIFI-ADDR" "$log" | tail -1 | tr -d '\r')
[ -n "$line" ] || done_ "判定：スタックちゃんは動いていますが、Wi-Fi につながっていません。画面に「WiFi setup / connecting」と出ていれば、ルーターの近くで電源を入れ直してください"
read -r _ ip code <<< "$line"; echo "  スタックちゃん：$ip（16桁 $code）"
say "2/3 RDK"
RDK=; for h in 192.168.10.15 192.168.128.10; do nc -z -G 3 "$h" 22 2>/dev/null && { RDK=root@$h; break; }; done
[ -n "$RDK" ] || done_ "判定：RDK が見つかりません。RDK の電源と、Mac が同じ Wi-Fi かを確かめてください"
key=; for k in "$keys/id_court" ~/.ssh/id_ed25519 ~/.ssh/id_rsa "$keys/id_rdk"; do [ -f "$k" ] && ssh -o BatchMode=yes -o ConnectTimeout=7 -o HostKeyAlias=192.168.128.10 -o UserKnownHostsFile="$keys/known_hosts" -i "$k" "$RDK" true 2>/dev/null && { key=$k; break; }; done
[ -n "$key" ] || done_ "判定：RDK に鍵で入れません。court を一度最後まで動かすと鍵が入ります"
opts=(-o ConnectTimeout=7 -o HostKeyAlias=192.168.128.10 -o UserKnownHostsFile="$keys/known_hosts" -i "$key")
say "3/3 RDK からスタックちゃんへ合図を8秒送ります（今、頭を1回タッチしてください）"
ssh "${opts[@]}" "$RDK" 'pkill -f "[o]bserve.py"; pkill -f "[c]ourt_eyes"' 2>/dev/null
ssh "${opts[@]}" "$RDK" "ping -c 3 -W 1 $ip >/dev/null && echo '  ping：とどく' || echo '  ping：とどかない'"
res=$({ cat game/rdk/wifi_gaze.py; cat <<'PY'

import sys,time
g=WifiGaze(sys.argv[1],sys.argv[2]); n=0; got=0; lat=[]; armed=False; t=time.monotonic()
import socket
while time.monotonic()-t<8:
    before=g.ack; g.send('center',time.monotonic())
    if g.ack!=before: got+=1
    armed=armed or g.armed; time.sleep(.1)
print(len(g.sent), got, int(armed))
PY
} | ssh "${opts[@]}" "$RDK" python3 - "$ip" "$code")
read -r sent got armed <<< "$res"
echo "  返事：$got 回（8秒で約80回が目安）　頭タッチ：$([ "$armed" = 1 ] && echo とどいた || echo とどかず)"
if [ -z "$got" ]; then done_ "判定：RDK で点検を動かせませんでした"
elif [ "$got" -ge 40 ]; then done_ "判定：スタックちゃんと RDK のつながりは正常です。court をもう一度開けば動くはずです"
elif [ "$got" -gt 0 ]; then done_ "判定：返事が少なすぎます（Wi-Fi が弱い）。スタックちゃんをルーターに近づけて、もう一度"
else done_ "判定：スタックちゃんが合図に返事をしません。スタックちゃんの電源を一度切って入れ直し、もう一度この点検を"
fi
