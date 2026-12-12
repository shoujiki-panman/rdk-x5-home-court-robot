# 目のいい裁判長 | 卓上テスト

「耳のいい司会と、目のいい裁判長。」の最初の実験。司会は既存のタヌ吉。机に置いた K151 は左右の話し手に顔を向ける。歩行機構と証拠品の認識は使わない。まず画面だけで挙手と「待った！」を確認できる。

## 1. 画面で始める

RDK X5 / Ubuntu 22.04 / TogetheROS.Bot Humble を想定する。USB カメラを 640×480 で使用。カメラから見て左が原告、右が被告。顔、肩、肘、手首を入れ、中央を空ける。被写体に説明し同意を得てから起動する。旧 live_web.py など同じカメラを使うプログラムを止める。

RDK 側のプロジェクト直下で次を実行する。TROS の Python を使う。ROS 2 の探索はこのボード内に限定する。

```sh
source /opt/tros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1
python3 -c 'import rclpy; from ai_msgs.msg import PerceptionTargets'
for pkg in hobot_shm hobot_usb_cam hobot_codec mono2d_body_detection face_landmarks_detection; do
    ros2 pkg prefix "$pkg"
done
ros2 launch ./court.launch.py
```

不足するパッケージは [人体検出](https://d-robotics.github.io/rdk_doc/en/Robot_development/boxs/body/mono2d_body_detection/) と [顔106点](https://d-robotics.github.io/rdk_doc/en/Robot_development/boxs/body/mono_face_landmarks_detection/) の X5 用手順を参照。TROS のインストール先が違う場合は環境の setup.bash に合わせる。サンプルの映像配信用 Web サーバーは起動しない。

RDK の別端末で以下を実行する。

```sh
source /opt/tros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1
python3 court_eyes.py --origin http://localhost:8787
```

ブラウザを使う PC では [ゲーム側の同名ブランチ](https://github.com/shoujiki-panman/ouchi-court/blob/codex/court-stage3/COURT_EYES.md) を起動する。同じ PC から既存の SSH 設定を使い、USER と RDK_HOST を置き換えて転送する。

```sh
ssh -N -L 127.0.0.1:8765:127.0.0.1:8765 USER@RDK_HOST
```

RDK の端末に出た Private PC link をその PC のブラウザで開き「ふたりで対戦」。URL は一時鍵を含むので記録や共有はしない。録画は鍵がアドレス欄から消えた後に始める。再読込時は同じリンクを開き直す。違うポートなら --origin を完全一致させる。ローカルネットワークの許可が必要なブラウザもある。左右の席が逆なら --flip。

## 2. 卓上の K151 のみで首を動かす（任意）

**ストライダーなど歩行用の改造機には使用しない。** USB を指定しなければ機体には何も送らない。既存ファームのままで画面テストが可能。書き込みは現状のファームを置き換えるため、復元手順を確保し、使用機体と変更範囲を確認してから行う。

- 専用スケッチは [CourtGaze.ino](firmware/CourtGaze/CourtGaze.ino)。[M5StackChan 1.1.1](https://github.com/m5stack/StackChan-BSP) の K151 用 Arduino 環境、USB CDC、115200 bps。実機ビルドは要確認。水平軸の原点を純正手順で確認し、平らな場所で衣装やケーブルと干渉しない状態にする。
- USB シリアルを RDK に接続。pyserial 3.5 が必要。ポートを確認して起動時に `--usb /dev/ttyACM0` などを付ける。左右の首振りだけが逆なら --invert。USB 出力表示は物理的な動作確認を意味しない。
- 初期状態は黄色、停止。画面の接続を確認してから頭頂部のタッチセンサーに触れると緑、作動。目標は中央と左右 16 度、速度指定 180。縦軸と歩行の指令はない。別のモーターをつながない。
- **停止** は頭頂部に再度触れる。無通信 1.2 秒でも停止しトルクを解除する。異常時は本体電源を切る。再開は接続を確かめてから再度タッチする。原点と停止動作を確認できるまでは画面だけで試す。
- 終了は機体停止、ブラウザで閉廷、RDK の両端末と SSH を Ctrl+C。接続し直す場合は新しい一時リンクを使う。

## 3. 検証と切り分け

USB → shared memory NV12 → BPU の人体・顔検出 → 顔ランドマーク推論。court_eyes が二つの ROS 2 トピックを購読し、左右の状態を別々に更新する。手と顔の状態はそれぞれ 350 ms で失効する。PC の音量と口元はブラウザの受信時刻で照合する。ネットワーク遅延、顔の向き、笑い、手で口を隠す動作に弱い。本人や感情の判定はしない。

- `/hobot_mono2d_body_detection` の body_kps で肩・肘・手首を確認。肩幅の45%以上、手首が肩より高い状態が約0.32秒続くと挙手。下ろして0.40秒で再受付する。見失っただけでは再受付しない。
- `/hobot_face_landmarks_detection` の face_kps で、正規化した顔下部中央の点の縦方向のばらつきの変化を見る。0.45秒の安定後に広がると open 候補。表情・発話意図の確定情報ではない。しきい値は court_vision.py 内の仮値。
- /eyes は 127.0.0.1 のみ、指定した Origin と鍵を検証する。PC から look を受け、左右の口元状態、挙手番号、更新状態、出力方式のみ返す。カメラ映像や点列の保存・送信は行わない。ゲーム側のマイク音声は従来の Gemini Live を使う。
- 検出できない時は両端末の環境変数を確認。顔が48画素未満、同じ側に複数人、フレーム中央付近では保留する。センサーのタイムスタンプが端末時刻や単調時計と一致しない場合も保留。端末の5秒ごとの数値は受信 Hz であり、BPU 自体の FPS ではない。

```sh
python3 -m unittest discover -s tests -v
ros2 topic hz /hobot_mono2d_body_detection
ros2 topic hz /hobot_face_landmarks_detection
```

実測欄は現地で記入する。30秒以上連続で両処理を動かし、BPU 使用状況の実測とログ、左右各5回の挙手、続きのある沈黙とない沈黙、カメラ切断を確認する。以前の YOLO の FPS は別モデルの結果なので流用しない。

| 項目 | 実測 |
|---|---|
| X5 のモデル名・バージョン・BPU 使用状況 | 未測定 |
| 受信 Hz（人体／顔）・操作から演出までの遅れ | 未測定 |
| 挙手の検出、重複、誤検出 | 未測定 |
| 「待った！」の成功と誤介入 | 未測定 |
| 停止と通信切断からの復帰 | 未測定 |
