# RDK X5 でふたりの口元の動きを見る

従来の `python3 live_web.py` は変更前と同じ物体検出用。新しい `--listen` は別の実行モードで、MJPEG 配信と YOLO の初期化を行わない。同じ USB カメラを使う別のプログラムは先に止める。カメラに映る人全員に説明してから使う。

## 接続

1. RDK 上でこのブランチの `live_web.py` と `listening.py` を同じディレクトリに置く。Python 3、OpenCV とその正面顔分類器が必要。分類器がない場合は Ubuntu の `opencv-data` を入れるか `--cascade` で XML の場所を指定する。
2. カメラを固定し、画像の左半分に一人目、右半分に二人目が各一人映るようにする。逆の場合は `--flip` を付ける。証拠台だけを映す配置では動作しない。
3. RDK 側で次を実行する。既定ではモーターは動かない。

```sh
python3 live_web.py --listen --camera 0 --origin http://localhost:8787
```

4. [おうち裁判の同名ブランチ](https://github.com/shoujiki-panman/ouchi-court/blob/codex/listening-judge/LISTENING.md) を開発用 PC で起動する。同じ PC から RDK に SSH 転送する。接続先と鍵は普段の設定に合わせる。

```sh
ssh -N -L 127.0.0.1:8765:127.0.0.1:8765 USER@RDK_HOST
```

5. RDK のターミナルに出る接続用 URL をその PC で開く。「ふたりで話す」を選び、交互に口を動かす。必要ならブラウザのローカル接続を許可する。URL は起動ごとに変わる鍵を含むため共有しない。再読込時は元の接続用 URL を使う。終了時は RDK で Ctrl+C。
6. うなずきを試す場合だけ、[対象 Strider ファームウェア](https://github.com/Yeq6X/stackchan-strider/blob/852ae848d90ea7e85ada61842ec20ac88a86a82b/firmware/src/main.cpp) と可動域、衣装の干渉がないことを確認し、起動時に `--strider 機体のLAN内IPv4アドレス` を追加する。上下軸の `/api/look?pitch=` に 9 度（うなずき）か 5 度（待機）を送り、0 度に戻す。指令間隔は最低 3 秒。左右軸が歩行に使われる構成なので、顔の左右旋回・横の傾き・歩行の指令は出さない。

## 判定の限界

正面顔を各半分で一つずつ探し、正規化した口元と顔の上部の画素差を比較する CPU 処理。視線、本人や感情は識別しない。ぶれ、暗さ、遮蔽、検出枠の動きに弱い。顔がない、複数いる、顔位置が大きく変わる、処理間隔が開く場合は unknown に戻す。0.7 秒以上前の判定は破棄する。照明、距離、席の向きで動きと静止が分かれるか実機で要調整。

ローカル通信は指定した送信元と起動時の鍵を確認する。POST /listen の本文は gesture が idle、nod、wait のいずれか。返すのは左右の moving / still / unknown と鮮度、上下軸の接続状態だけ。映像は配信も保存もしない。ゲームのマイク音声とテキストは引き続きゲーム側のクラウド処理を使う。

## テスト

`python3 -m unittest discover -s tests -v` で合成データ、ローカル HTTP、模擬サーボの検査を行う。カメラ、モーター、実際の会話での正解率を測るテストは別途必要。
