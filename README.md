# Home Court Robot — RDK X5 + StackChan

My entry for the **Robotics Dream Keeper Challenge 2026 Winter**.

**A physical host for a three-round family debate game.** Two players explain their sides in an existing speed trial. An RDK X5 runs body detection and face landmarks locally while StackChan brings the Tanukichi host into the room. The current filming build uses the PC for the existing game and audio, with visual cues to guide the robot's head and display.

日本語：きょうだいや親子の小さなもめごとを、3ラウンドのおうち裁判で楽しく話し合う卓上ロボットです。RDK X5 のカメラによる観測を使い、タヌ吉が参加者のほうを向く体験を目指します。現時点では PC のゲーム画面と音声も使います。

![What the judge shows](docs/stage3/robot-face.png)

*Rendered by the real robot sketch running on a computer. Photos of the hardware follow with the demo video.*

## Status

Stage 3 filming build, 29 December 2026. Final demo and showcase links are pending.

| Part | State |
| --- | --- |
| Three-round trial, scoring, thinking time, verdict, penalty | Synthetic end-to-end test passed with stand-ins. The latest real filming trial ended partway; scoring and music still require live verification. |
| Judge's face and signed Wi-Fi link | Built and flashed on my K151 on 28 December. The robot answers signed packets from the RDK. The participant confirmed that the robot turned toward the camera-detected person after the firmware update. The [changes after that run](docs/stage3/technical-guide.md#changes-after-the-second-hardware-run-29-december) were checked by automated tests; the latest music and scoring changes are not yet verified in a complete hardware trial |
| Body and face models on the RDK X5 | The two ROS inference pipelines publish at 15 results/s. Face ROI messages do not necessarily contain landmarks. The additional 29 December 60 s run records CPU 14.7%, BPU 8.0%, and continuous result streams ([benchmark](docs/stage3/benchmark.md)); motion latency was not measured. |
| Setup | StackChan (K151) stands on the table on its own. The RDK X5 and its USB camera stand apart, between the players at face height. The printed body and the judge's chair are not part of this version |

[Stage 1](docs/stage1/README.md) · [Stage 2 proposal](docs/stage2/proposal.md) · [Roadmap](ROADMAP.md)

## The game on the Mac (29 December)

The current filming version keeps the existing on-screen three-round おうち裁判 in `game/live/`, with the character Tanukichi on StackChan. RDK X5 supplies local body and face-landmark observations to the game; it does not decide who wins. The Mac runs the original dialogue and audio, and the screen is still used for the game and lawyers.
Each meaningful, non-repeated statement now scores at least 5 points; lawyer hints are limited to once per player per match, and only the round winner receives a recorded lawyer reaction. In the filming mode, the BGM follows committed round boundaries.

Local changes after the filming session began (synthetic tests; the participant observed head movement, but complete live verification remains pending):

- The robot looks toward the detected player whose turn it is, including when they are silent; when only one face is in view, it follows that face. Ambiguous or stale camera input is not used to trigger a side. The head-touch arming and signed-heartbeat stop remain in the existing firmware.
- A sustained observable facial-landmark change during a silent turn can prompt the same optional hint earlier; a face is never used to infer guilt, truth or score. Ponko and Kon-ta give hints rather than commenting on every successful move.
- Score, winner, penalty roulette and the penalty countdown are sent using the existing StackChan display commands; the PC also gets a final results card.

The start screen reports whether the robot is waiting, connected but motion-disabled, or manually armed. Green enables motion; yellow does not. Names and the topic are collected before scoring begins.

The experimental screenless three-round version described below remains in `game/public/`; its distinct behaviour should not be attributed to the current filming version.

## Screenless experimental version: how a trial works

1. The plaintiff and the defendant speak once each per round: their side, a counter, and a deciding point worth double.
2. A silent player gets a hint after 6 s and passes after 8 s more. Any speech restarts the clock. "Wait" (「待って」) adds 15 s. If the camera sees the player whose turn it is stay quiet with knitted brows, the clerk asks 「ヒントいる？」 sooner and gives one hint. The face is compared only with that player's own first frames and is never commented on.
3. If the other player's **mouth moves while a voice is heard**, the judge turns to them and calls 「静粛に！」. The first time is a warning. After that, the player who was interrupted gets 10 points. When the camera is not sure, nobody is penalised.
4. After six turns the judge reads the score and the verdict, and picks a silly, harmless penalty.
5. During a trial, a touch on the head or 「とめて」 pauses the game, and the next touch resumes it from where it stopped.
6. After 「これにて閉廷！」 the clerk thanks both players, asks how it went, and a playful chat in Japanese grows from their answer. 「おしまい」, 「バイバイ」 or a touch on the head ends it, and it ends by itself after 5 minutes.

The screenless version is a separate experiment; the filming version uses the existing game to keep the turns.

## Quick Start

You need an RDK X5 (RDK OS 3.5.0, TogetheROS.Bot Humble), a USB camera, a Mac with Node.js 22 and Chrome, and optionally an M5Stack StackChan (K151). StackChan stands on the table on its own and needs only Wi-Fi. Place the RDK X5 and the camera apart from it, between the players at face height. The Mac runs the on-screen game, dialogue and sound. The camera must see both players with adequate distance for landmarks.

**Try it with only a Mac.** Tick 「画面なし（スタックちゃんだけ）で遊ぶ」 on the title page, then press 「ふたりで対戦」. The page shows what the robot's face would show.

```sh
git clone --branch stage3 https://github.com/shoujiki-panman/rdk-x5-home-court-robot
cd rdk-x5-home-court-robot/game && bash rdk/play.sh
```

**Launch with the RDK X5.** On the board, start the camera and both models:

```sh
git clone --branch stage3 https://github.com/shoujiki-panman/rdk-x5-home-court-robot
cd rdk-x5-home-court-robot
source /opt/tros/humble/setup.bash
ros2 launch ./launch/court.launch.py
```

On the Mac, stop `play.sh` if it is running, then:

```sh
cd rdk-x5-home-court-robot/game
RDK_CAMERA_WIDTH=640 RDK_HOST=user@board RDK_ALIAS=known-host-name bash rdk/start.sh
```

`RDK_ALIAS` is the board's name in your known-hosts file (`RDK_KNOWN_HOSTS` sets the file). Add `RDK_COURTGAZE=wifi` to use StackChan, then touch its head to arm it. On a Mac, `bash scripts/rdk.sh board`, `game` and `bench` do the copy, launch, play and measurement steps over SSH. Building the robot sketch is described in the [technical guide](docs/stage3/technical-guide.md#robot-sketch).

**One click on a Mac.** With StackChan on the Mac's USB and the RDK on the same Wi-Fi, double-click `scripts/court.command`. It does every step above, reads the robot's address over USB, and opens the game. When the start screen reports connected with motion OFF, touch the head once; confirm green (motion ON), then select the two-player game. The head touch arms the robot, not the on-screen game. The first run needs `arduino-cli` and the board settings described in the [technical guide](docs/stage3/technical-guide.md#robot-sketch).

**Stop.** Touch StackChan's head: the motors go limp at once. Then press Ctrl+C on the Mac and on the board. If the Mac, the RDK or the Wi-Fi stops, the robot goes limp by itself after 1.2 s.

**Recover.** Start the board's launch file, then `start.sh`, then touch the head again. The robot never re-arms by itself. If only the voice connection drops, press 「再開する」 to continue the same trial.

## Tests

```sh
python3 -m unittest tests/test_benchmark.py
cd game
node --test tests/*.test.mjs
node --test live-tests/*.test.mjs   # the game in game/live, with the lawyer hints
python3 -m unittest tests/test_*.py
ROBOT=1 NODE_PATH=<playwright node_modules> node tests/gpt-live-e2e.cjs
M5GFX=<M5GFX/src> bash tests/firmware/run.sh /tmp/faces
```

## Repository

| Path | Contents |
| --- | --- |
| `launch/` | ROS 2 graph: camera, body model, face landmark model |
| `game/rdk/` | Cue logic for the RDK, the Mac bridge, and the robot sketch (`CourtWifi`) |
| `game/live/` | Current three-round on-screen game with RDK/StackChan bridge |
| `game/public/` | Experimental screenless game. Copied from [ouchi-court](https://github.com/shoujiki-panman/ouchi-court) `gpt-live-switch`, commit `5e8c10d` |
| `scripts/benchmark.py` | Measures both models during a trial |
| `scripts/court.command` | One-click launcher for a Mac |
| `docs/stage3/` | [Technical guide](docs/stage3/technical-guide.md) and [benchmark](docs/stage3/benchmark.md) |

## License

Code: [MIT](LICENSE). Images, voices and third-party software keep their own terms: see [NOTICE](NOTICE.md).
