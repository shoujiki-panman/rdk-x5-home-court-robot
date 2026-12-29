# Technical guide

## Architecture

```mermaid
flowchart LR
    subgraph X5["RDK X5"]
        CAM["USB camera<br/>640 × 480"] --> BODY["Body, face and hand model<br/>BPU"]
        BODY --> FACE["106 face landmarks<br/>BPU"]
        CAM --> FACE
        BODY --> EYES["court_eyes<br/>who moves their mouth, who raises a hand"]
        FACE --> EYES
        EYES --> CUE["/court/judge_cue"]
    end
    subgraph MAC["Mac, out of sight"]
        GAME["Game<br/>turns, clock, score"] <--> VOICE["Mic and speaker"]
    end
    EYES <-->|"states only, over SSH"| GAME
    GAME <-->|"speech and text"| CLOUD["Voice AI, verdict text"]
    EYES -->|"signed UDP: side and face"| BOT["StackChan<br/>head and display"]
    CUE -.->|"later"| CHAIR["Judge's chair (not in this version)"]
```

Two BPU models run at the same time for the whole trial, while the CPU matches their results with the sound level from the Mac.

**Camera images never leave the RDK.** The Mac receives only mouth states, raised-hand counters, track numbers and freshness. The microphone audio goes to the voice service that runs the dialogue. A photo is sent only if an adult presses the evidence button on the Mac. It comes from the Mac's camera and goes to the voice service in use: Google Gemini Live by default, or OpenAI GPT-Live when it is selected.

## Interfaces

| Name | Type | Direction |
| --- | --- | --- |
| `/image`, `/hbmem_img` | camera image, shared-memory NV12 | camera → models |
| `/hobot_mono2d_body_detection` | `ai_msgs/msg/PerceptionTargets` | body model → face model, `court_eyes` |
| `/hobot_face_landmarks_detection` | `ai_msgs/msg/PerceptionTargets` | face model → `court_eyes` |
| `/court/judge_cue` | `std_msgs/msg/String`: `hint`, `hurry`, `order`, `pass`, `round`, `verdict`, `dance` | `court_eyes` → a later chair; nothing subscribes in this version |
| `POST 127.0.0.1:8765/eyes` | JSON, about 10 times a second, one-time key and fixed origin | game ↔ `court_eyes`, through the SSH tunnel |
| UDP 48765 | 25 or 30 bytes with a truncated HMAC-SHA256 tag and a rising sequence number | `court_eyes` → StackChan |

The game sends where to look and what to show, for example `n5-1` (count 5, defendant), `s80-50` (score), `q` (silence) or `r6-1` (penalty wheel stopping at 6).

## Matching sound and vision

A voice alone does not say who spoke. A moving mouth alone may be a smile.

- The mouth is judged by the change in vertical spread of the central lower-face landmarks over 0.21 s, relative to the size of the face. Shifting the head moves all the points together and is ignored.
- A speaker is accepted only if one mouth moves while the microphone hears a voice, and the face keeps the same track. Two moving mouths give no answer.
- An interruption must last 0.45 s, must not fall within 1.5 s of a change of turn, and is never judged while the judge is speaking.
- Noise with both mouths still does not restart the thinking clock.
- Cues expire quickly: 0.32 s for a face, 0.65 s for a stream. Old results never move the robot.
- **A stuck player gets help.** For each face, the RDK compares the gap between the brows and the eyes with that face's own first 8 frames. When the gap shrinks by 14 % for 4 frames in a row, the snapshot marks the seat as `frown`. If the player whose turn it is has a still mouth, has been quiet for 2.5 s and keeps that look for about 1.2 s, the clerk asks 「ヒントいる？」 and gives one hint, before the 6 s hint. Expressions never change the score and the clerk never mentions them (`game/rdk/court_vision.py`, `game/public/app.js`).

## Setup and calibration

1. StackChan stands on the table on its own; it needs only power and Wi-Fi. The RDK X5 and the USB camera stand apart from it. Place the camera between the players at face height. As seen by the camera, the plaintiff is on the left and the defendant on the right. Keep the middle of the picture empty.
2. Set `RDK_CAMERA_WIDTH` to the width of the image (640 for this launch file). The two seats split at half of it. A wrong value puts the border in the wrong place.
3. Press 「ふたりで対戦」 and check the line at the bottom of the page: it should report two faces.
4. Let each player speak in turn. The line should name the right seat. If the seats are swapped, swap the players.
5. Check that StackChan turns to the plaintiff when the plaintiff is called.

## Robot sketch

The sketch replaces the software on the robot. **Back it up first**: `bash game/rdk/backup_mac.sh`. It is only for a K151 standing on a table, not on a walking base.

1. In the Arduino IDE, install the M5Stack board package and the libraries M5StackChan 1.1.1, M5Unified and M5GFX.
2. Open `game/rdk/CourtWifi/CourtWifi.ino`, choose M5CoreS3, enable USB CDC on boot and PSRAM, and choose a partition scheme with enough room for the app. The pictures take about 570 KB.
3. Flash, close the serial monitor and run `python3 game/rdk/setup_wifi.py` to store the Wi-Fi settings over USB.
4. Start `start.sh` with `RDK_COURTGAZE=wifi` and enter the address and the 16-digit code shown on the robot.

The robot code can be tested without a robot: `game/tests/firmware/run.sh` compiles the real sketch for a computer and drives it with the real RDK sender. It does not test the motors, the touch sensor, the Wi-Fi or the ESP32 build.

## Fixes after the first hardware test (28 December)

The sketch was built and flashed on my K151 on 28 December, and it joined the 2.4 GHz Wi-Fi. A signed packet sent from the RDK was answered by the robot. In the game, however, the robot never armed. Four changes followed:

- **Late replies.** The RDK accepted a reply only to its newest heartbeat, and it sends one every 0.15 s. Over Wi-Fi the robot's reply took about 0.2 s, so every reply was dropped. Now a reply to any heartbeat sent in the last 0.65 s counts, and the newest one sets the armed state (`game/rdk/wifi_gaze.py`).
- **Wi-Fi power save is off** on the robot, which shortens the reply time.
- **Pairing over USB.** While it is not armed, the robot prints its IP address and its code on the USB serial line, and nowhere else. The Mac launcher reads them, so nobody types them.
- **Start with a touch.** In the screenless mode, touching StackChan's head starts 「ふたりで対戦」. A Chrome profile used only for this game lets sound and the microphone start without a click.

`scripts/court.command` does everything on a Mac in one double-click: it checks the fixes, rebuilds and flashes the sketch only when it changed, reads the robot's address over USB, connects to the RDK with a key, starts the camera and both models, opens the game, and runs the 60 s measurement once the robot is armed. It stops everything when its window closes.

What was verified on the hardware, and what was not:

| Item | State on 29 December |
| --- | --- |
| Sketch built and flashed on the K151, Wi-Fi joined | Done |
| Both BPU models running on the RDK X5 | Done, 15 results/s each |
| Robot answers a signed packet from the RDK | Done |
| Late-reply fix | Tested against a stand-in robot that answers 0.2 to 0.5 s late |
| Full trial with the robot turning and showing the face | Played to the end on 29 December |

## Changes after the second hardware run (29 December)

The game ran to the end with the robot, and the run showed what the screenless version had lost compared with the screen version. These were changed, and checked by the automatic tests only:

- The face shows the whole tanukichi, and it stays on the screen between cues.
- Each scored turn shows both totals on StackChan, plays the coin sound and lets the clerk add the points ("+10点！").
- The clerk asks both names before round 1. A name alone is not counted as a turn.
- The clerk sums up each point (「つまり〇〇さんは〜ってことだね！」) before asking the other player how they will answer.
- After the verdict, Ponko gives each player one tip for next time.
- Every voice session is told to speak only Japanese, and gets the readings of court words (原告＝げんこく and so on). Text read by the Mac voice and the judge's voice is converted to hiragana first.
- A touch on the head or 「とめて」 pauses the trial; the next touch resumes it. The clerk keeps each line to about 20 characters and stays quiet during a player's turn.
- The RDK sends heartbeats itself every 0.1 s while the game has asked in the last 3 s, so a game window behind other windows no longer drops the link. StackChan keeps its code across restarts.
- After the verdict the voice session stays open for a playful chat with tanukichi. 「おしまい」, 「バイバイ」, a touch on the head, or 5 minutes ends it.
- The camera offers a hint to a stuck player, as described under [Matching sound and vision](#matching-sound-and-vision).
- Recognising evidence objects is still not in this version.

## Safety

- **Limp by default.** The motors have no torque until someone touches the head.
- **Stop:** touch the head again. Torque is released at once.
- **Lost link:** without a valid command for 1.2 s, the robot stops and releases its torque. It must be touched to start again.
- **Limited motion:** only the horizontal axis moves, 16° to each side, at a reduced speed.
- **A picture cannot move the robot.** Display packets neither turn the head nor extend the arming time.
- **Signed commands:** each start of the robot makes a new code. Unsigned, repeated or late packets are ignored.
- Keep the area around the neck clear. If anything looks wrong, switch the robot off.
- Penalties come from a fixed list of harmless actions.

## Known issues

- Laughing, chewing or a hand in front of the mouth can look like speech or hide it. The game then does nothing.
- Both faces must stay in view and be at least 48 pixels wide.
- The dialogue needs the internet. If the voice service drops, the Mac says so aloud and the trial can be resumed.
- The game speaks Japanese only.
- **Changed from the Stage 2 plan:** the judge no longer walks during the deliberation, and the 3D-printed body and the judge's chair could not be finished in time, so StackChan stands on the table on its own. Its job is now to keep the turns, because that changes how the game is played. Recognising an object as evidence with YOLO11n is not part of this version.

## Recovery

| Symptom | What to do |
| --- | --- |
| The page says 「顔待ち」 | Look at `ROS message Hz` in the `start.sh` window. If `body` is 0, restart the launch file. If only `face` is 0, move into view |
| Wrong seat is named | Check `RDK_CAMERA_WIDTH`, then the seating |
| The robot shows an address and a code | It is not armed. Start `start.sh`, enter the code, then touch the head |
| The robot went limp during a trial | The link was lost. The trial continues by voice. Touch the head once 「Wi-Fi接続・頭にタッチ」 is shown |
| 「接続が切れました」 | Press 「再開する」. The score and the turn are kept |
