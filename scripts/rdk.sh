#!/bin/bash
# Mac から RDK X5 を動かす。ターミナルを2つ使う。
#   bash scripts/rdk.sh board   1つ目：カメラと2つの AI を起動（終わるときは Control+C）
#   bash scripts/rdk.sh game    2つ目：ゲームを開く
#   bash scripts/rdk.sh bench   対戦しながら、もう1つのターミナルで60秒測る
# 接続先が違うときは、先頭に RDK_HOST=root@アドレス を付ける。
set -eo pipefail
cd "$(dirname "$0")/.."
export RDK_HOST=${RDK_HOST:-root@192.168.128.10}
export RDK_ALIAS=${RDK_ALIAS:-${RDK_HOST#*@}}
export RDK_KNOWN_HOSTS=${RDK_KNOWN_HOSTS:-$HOME/Developer/rdk-keys/known_hosts}
export RDK_CAMERA_WIDTH=${RDK_CAMERA_WIDTH:-640}
if [[ -z "$RDK_KEY" && -f "$HOME/Developer/rdk-keys/id_rdk" ]]; then RDK_KEY=$HOME/Developer/rdk-keys/id_rdk; fi
export RDK_KEY
opts=(-o ConnectTimeout=7 -o HostKeyAlias="$RDK_ALIAS" -o UserKnownHostsFile="$RDK_KNOWN_HOSTS" -o StrictHostKeyChecking=yes)
if [[ -n "$RDK_KEY" ]]; then opts+=(-i "$RDK_KEY"); fi
ros='source /opt/tros/humble/setup.bash && cd ~/court'
case "$1" in
board)
  COPYFILE_DISABLE=1 tar -cf - launch scripts/benchmark.py | ssh "${opts[@]}" "$RDK_HOST" 'mkdir -p ~/court && tar -xf - -C ~/court
    if ! ls /dev/video* >/dev/null 2>&1; then echo "カメラが見つかりません。USB-A に差し直してください"; exit 1; fi
    if pgrep -x hobot_usb_cam >/dev/null || pgrep -f "[l]ive_web.py" >/dev/null; then echo "前のカメラのプログラムが残っています。RDK を再起動してください"; exit 1; fi
    source /opt/tros/humble/setup.bash || { echo "TROS が見つかりません"; exit 1; }
    for p in hobot_shm hobot_usb_cam hobot_codec mono2d_body_detection face_landmarks_detection; do
      ros2 pkg prefix $p >/dev/null 2>&1 || { echo "足りないもの: $p"; miss=1; }
    done
    [ -z "$miss" ] && echo "準備OK。カメラと AI を起動します"'
  exec ssh -t "${opts[@]}" "$RDK_HOST" "bash -c '$ros && exec ros2 launch ./launch/court.launch.py'";;
game) exec bash game/rdk/start.sh;;
bench)
  ssh "${opts[@]}" "$RDK_HOST" "bash -c '$ros && python3 scripts/benchmark.py --seconds 60 --label \"during a trial\"'" || echo "↑ この結果をそのまま送ってください"
  mkdir -p evidence/stage3
  ssh "${opts[@]}" "$RDK_HOST" 'cd ~/court/evidence/stage3 && tar -cf - *.json' | tar -xf - -C evidence/stage3 && echo "保存しました: evidence/stage3/";;
*) sed -n '2,7p' "$0"; exit 1;;
esac
