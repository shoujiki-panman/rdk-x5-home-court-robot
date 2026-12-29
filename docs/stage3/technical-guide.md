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
    subgraph MAC["Mac, game screen and audio"]
        GAME["Game<br/>turns, clock, score"] <--> VOICE["Mic and speaker"]
    end
    EYES <-->|"states only, over SSH"| GAME
    GAME <-->|"speech and text"| CLOUD["Voice AI, verdict text"]
    EYES -->|"signed UDP: side and face"| BOT["StackChan<br/>head and display"]
    CUE -.->|"later"| CHAIR["Judge's chair (not in this version)"]
```

The two ROS inference pipelines run concurrently on the RDK X5. The filming build uses the game's expected turn and recent face presence to choose a gaze direction. The following detailed speech-interruption logic describes the separate experimental screenless mode unless explicitly noted.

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

## Matching sound and vision (experimental screenless mode)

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
3. Confirm the start-screen status. When it says connected but motion OFF, touch the head once. Confirm green before selecting 「ふたりで対戦」. The status line separates the face count from the landmark count; both players should be visible.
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

## Changes after the second hardware run (29 December; experimental screenless mode)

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
- **Limited motion:** the initial hardware trial used ±16° yaw. The filming revision is configured for ±40° yaw and a fixed 25° upward pitch; manual arming, clearance and physical verification are required.
- **A picture cannot move the robot.** Display packets neither turn the head nor extend the arming time.
- **Signed commands:** the robot retains its pairing code across restarts and the sender uses fresh authenticated sequences. Unsigned, repeated or late packets are ignored.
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

### Live filming diagnostics (29 December, after the Duet handoff)

The USB camera and both topic streams continued at about 15 Hz. Initially the browser reported zero faces even though the face-landmark topic contained 75 face ROIs in five seconds. Those messages had no landmark points. The official [face-landmarks implementation](https://github.com/D-Robotics/face_landmarks_detection/blob/develop/src/face_landmarks_det_node.cpp) normalizes each ROI by 1.25 and filters expanded dimensions of 255 pixels or more (see `NormalizeRoi` and `roi_size_max_` in its header). The on-device diagnostic classified 46/46 face ROIs as too near. Moving the camera farther away is needed for actual 106-point output; do not present a nonzero face count as proof of landmarks.

The revised observer reports face-box presence separately from available 106-point landmarks and uses a valid face box only for seat gaze. If landmarks are unavailable, no visual early hint is triggered and the normal silence timer remains. On the restarted real RDK, a separate read-only diagnostic using the active observer's Vision class reported one right-seat face in all 61 frames over four seconds, zero landmark faces. This verifies presence/seat detection, not physical motor motion or the face-landmark hint behavior. No raw camera image was saved in this diagnostic.

### Current filming-build start and checks

- The start screen shows pending, connected with motion off, and confirmed motion on. The robot requires a physical head touch to arm; the screen game is started separately. A lost response resets the displayed readiness.
- The introduction requests the plaintiff's name, then the defendant's name; names do not consume any of the six scored turns. Both lawyers offer optional hints under equivalent conditions. Tanukichi's talking display follows the live clerk audio.
- Local regression: 28 selected Node tests passed, including name order, scoring, visual presence selection, stale input, protocol display packets, and arming-status display. This is not proof of actual motor or mouth animation.
- The yellow setup display contains pairing information; exclude it from all demo footage.

### Final filming build (20:18 JST)

Following real-device feedback, the original December 19 three-round game flow and scoring rules were restored from the existing game. The filming build adds only name and topic introductions (unscored), the existing large score visual and a coin sound, progressively more intense BGM at the three round boundaries, Japanese flying-text filtering, and the robot bridge. Each utterance captures the called player before the clerk calls the next one. The original game allows either player to start a round and requires the other player for its second move. The existing judge and penalty presentations are retained, with robot display cues. The original calm music still plays during the introduction. The RDK's recent face observations may guide early hints; hearing and silence remain the fallback. The selected 28 local Node tests passed; actual voice timing and motion require filmed verification.

At 20:12 JST a live, read-only five-second RDK aggregate contained 76 face ROIs, all on the right side and all too large for the landmark crop; zero landmark sets. The head orientation was reversed according to the participant. The camera-to-robot orientation now defaults to reversed (F toggles); when exactly one face is detected, the robot follows that face, regardless of the logical game seat; with two faces it follows the called game seat. Manual arming and timeout are unchanged; the later firmware revision below changes the angle limits.

Music files are excluded from the repository. The filming Mac has the existing game's three locally available BGM files; a contributor needs their own legitimately obtained copies in `game/live/bgm/` or a local configured directory.

### Final presentation and motion update (20:29 JST)

The original three-judge response from the court API is preserved rather than replacing its panel with round scores. The existing server uses Gemini Live for the clerk and the original Gemini, Mistral and Llama judge roles, with documented Gemini fallback and a score-forced final winner; the actual provider of each response is not independently verified. The local game now preloads the three existing music tracks and requests the next track as the score round/heat advances. The actual BGM controller passed an automated three-track switch test; local audio assets are deliberately excluded from Git. A separate, optional recording shortcut uses the synthetic example names Tanaka and Kato to avoid live name transcription errors. The normal start remains available.

A new firmware build succeeds with conservative limits of yaw ±40°, fixed upward pitch 25°, speed 500 on the M5StackChan 1.1.1 scale (SDK range yaw ±128°, pitch 0–90°). This requires manual touch arming and retains stop-on-touch/heartbeat expiry. The new binary was uploaded successfully before 20:31 JST and the Mac/RDK connections restarted. Physical movement of the new range still requires verification. Do not claim the new range in the video until the actual hardware run verifies it.

### Latest filming changes (20:50 JST)

The participant confirmed that the robot turned toward the detected person after the firmware update. A subsequent incomplete game reported round 2, two accepted turns, 0–0 scores and the debate track selected; audible switching was not confirmed. We changed the local music selection to follow only committed rounds, made track switches immediate, raised the quiet volume and prevented short fragments and automatic passes from consuming turns in the optional filming mode. All 29 selected synthetic regression tests passed. These changes have not been validated in a complete live game.
