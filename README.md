# Home Court Robot — RDK X5 + StackChan

My entry for the **Robotics Dream Keeper Challenge 2026 Winter**.

**A tabletop judge that keeps order in small family arguments.** Two players tell their sides in a three-round speed trial. An RDK X5 watches both mouths on its BPU, so the judge knows who is speaking. StackChan is the judge: it turns to the player whose turn it is, counts down the last five seconds, and calls for silence when the other player talks over them. There is no screen on the table.

日本語：きょうだいや親子の小さなもめごとを、3ラウンドのスピード裁判で楽しく解決する卓上ロボットです。RDK X5 がふたりの口元を見て、スタックちゃんの裁判長が番の人を向き、割り込みを「静粛に！」と止めます。

![What the judge shows](docs/stage3/robot-face.png)

*Rendered by the real robot sketch running on a computer. Photos of the hardware follow with the demo video.*

## Status

Final submission for Stage 3, 29 December 2026.

| Part | State |
| --- | --- |
| Three-round trial, scoring, thinking time, verdict, penalty | Works. Played end to end by an automatic test with a stand-in voice service and a stand-in RDK |
| Judge's face and signed Wi-Fi link | Built and flashed on my K151 on 28 December. The robot answers signed packets from the RDK. A full trial with the robot was played to the end on 29 December. The [changes after that run](docs/stage3/technical-guide.md#changes-after-the-second-hardware-run-29-december) were checked by the automatic tests only |
| Body and face models on the RDK X5 | Both run on the BPU at 15 results/s, CPU 11.9 %, BPU 6.7 % ([benchmark](docs/stage3/benchmark.md), 28 December, not yet during a trial) |
| Setup | StackChan (K151) stands on the table on its own. The RDK X5 and its USB camera stand apart, between the players at face height. The printed body and the judge's chair are not part of this version |

[Stage 1](docs/stage1/README.md) · [Stage 2 proposal](docs/stage2/proposal.md) · [Roadmap](ROADMAP.md)

## The game on the Mac (29 December)

`scripts/court.command` opens おうち裁判 as it is live on the web (the 17 December release) with the three-round 「ふたりで対戦」 of ouchi-court `duo-three-rounds`, in `game/live/`. The one change to the game: the lawyers of 「ひとりで挑戦」 also appear in 「ふたりで対戦」, as described next. When a player stays quiet for 12 s or asks for a hint, the hint comes from their own lawyer instead of the neutral clerk: Ponko or Kon-ta, each a separate Gemini Live session with its own voice, makes up one hint on the spot, once per player per game, and StackChan turns to that player. Only the lawyer of the side that won a round says a recorded line. Every real statement scores at least 5 points, and the music speeds up with the points and the rounds.

- **Input from the RDK X5 camera:** which seat's mouth is moving. StackChan turns to that player.
- **Output to StackChan:** the mouth moves while the clerk speaks, it reacts to 「異議あり！」 and 「静粛に！」, it smiles when points go up, and it shows the result picture at the verdict. It blinks while it waits.

The screenless three-round version described below is kept in `game/public/`.

## How a trial works

1. The plaintiff and the defendant speak once each per round: their side, a counter, and a deciding point worth double.
2. A silent player gets a hint after 6 s and passes after 8 s more. Any speech restarts the clock. "Wait" (「待って」) adds 15 s. If the camera sees the player whose turn it is stay quiet with knitted brows, the clerk asks 「ヒントいる？」 sooner and gives one hint. The face is compared only with that player's own first frames and is never commented on.
3. If the other player's **mouth moves while a voice is heard**, the judge turns to them and calls 「静粛に！」. The first time is a warning. After that, the player who was interrupted gets 10 points. When the camera is not sure, nobody is penalised.
4. After six turns the judge reads the score and the verdict, and picks a silly, harmless penalty.
5. During a trial, a touch on the head or 「とめて」 pauses the game, and the next touch resumes it from where it stopped.
6. After 「これにて閉廷！」 the clerk thanks both players, asks how it went, and a playful chat in Japanese grows from their answer. 「おしまい」, 「バイバイ」 or a touch on the head ends it, and it ends by itself after 5 minutes.

Remove the robot and the game changes: nobody keeps the turns.

## Quick Start

You need an RDK X5 (RDK OS 3.5.0, TogetheROS.Bot Humble), a USB camera, a Mac with Node.js 22 and Chrome, and optionally an M5Stack StackChan (K151). StackChan stands on the table on its own and needs only Wi-Fi. Place the RDK X5 and the camera apart from it, between the players at face height. The Mac runs the dialogue and sound, out of the players' sight.

**Try it with only a Mac.** Tick 「画面なし（スタックちゃんだけ）で遊ぶ」 on the title page, then press 「ふたりで対戦」. The page shows what the robot's face would show.

```sh
git clone https://github.com/shoujiki-panman/rdk-x5-home-court-robot
cd rdk-x5-home-court-robot/game && bash rdk/play.sh
```

**Launch with the RDK X5.** On the board, start the camera and both models:

```sh
git clone https://github.com/shoujiki-panman/rdk-x5-home-court-robot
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

**One click on a Mac.** With StackChan on the Mac's USB and the RDK on the same Wi-Fi, double-click `scripts/court.command`. It does every step above, reads the robot's address over USB, and opens the game. Touch StackChan's head to start the trial. The first run needs `arduino-cli` and the board settings described in the [technical guide](docs/stage3/technical-guide.md#robot-sketch).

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
| `game/public/` | The game. Copied from [ouchi-court](https://github.com/shoujiki-panman/ouchi-court) `gpt-live-switch`, commit `5e8c10d` |
| `scripts/benchmark.py` | Measures both models during a trial |
| `scripts/court.command` | One-click launcher for a Mac |
| `docs/stage3/` | [Technical guide](docs/stage3/technical-guide.md) and [benchmark](docs/stage3/benchmark.md) |

## License

Code: [MIT](LICENSE). Images, voices and third-party software keep their own terms: see [NOTICE](NOTICE.md).
