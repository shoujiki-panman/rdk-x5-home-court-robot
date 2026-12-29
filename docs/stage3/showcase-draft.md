<!-- Draft for projects/Shu-Project-HomeCourtRobot.md in the official repository. Replace every TODO before opening the pull request. -->
# Home Court Robot

- **Participant:** Shu
- **Stage completed:** 3
- **Repository:** https://github.com/shoujiki-panman/rdk-x5-home-court-robot
- **Demo video:** TODO
- **Community post:** TODO (Stage 3 update in Shu’s Discord challenge thread)
- **License:** MIT (code); see NOTICE for images, voices and third-party parts

## Summary

Home Court Robot is a tabletop judge for small family arguments. Two players tell their sides in a three-round speed trial. Without a judge, the louder player wins. So the robot has one job that changes the game: it keeps the turns.

An RDK X5 watches both players and runs two models on its BPU at the same time: body and face detection, and 106 face landmarks. It combines the movement of each mouth with the sound in the room to tell who is speaking. StackChan is the judge. It turns to the player whose turn it is, counts down the last five seconds of thinking time, and calls 「静粛に！」 (order!) when the other player talks over them. When the camera is not sure, nobody is penalised. The same face landmarks also notice when the player whose turn it is goes quiet with knitted brows. Then the clerk gently asks 「ヒントいる？」 and gives one hint, before the usual thinking time runs out. The face is compared only with that player's own first frames and is never commented on. After six turns it reads the score, gives a verdict and picks a silly penalty.

There is no screen on the table, and camera images never leave the RDK.

## Technical Highlights

- **RDK board / image:** RDK X5, RDK OS 3.5.0, TogetheROS.Bot Humble
- **AI models on the BPU:** `multitask_body_head_face_hand_kps_960x544`, `faceLandmark106pts`
- **BPU evidence and performance:** both models run on the BPU at the same time, 15 results/s each; body model inference median 9.0 ms (p95 14.0 ms); CPU 11.9 %, BPU 6.7 % over 60 s on 28 December, measured with the camera running but not yet during a trial ([benchmark](https://github.com/shoujiki-panman/rdk-x5-home-court-robot/blob/main/docs/stage3/benchmark.md))
- **Sensor fusion:** mouth movement from the camera with voice level from the microphone; both must agree for 0.45 s
- **Sensors and actuators:** USB camera on the RDK X5, standing apart between the players; microphone on the Mac; StackChan (K151) on the table on its own, with its head motor, display and touch sensor
- **ROS 2:** camera, codec, two inference nodes and `court_eyes`; game cues on `/court/judge_cue`

## Links and Evidence

- Quick Start: https://github.com/shoujiki-panman/rdk-x5-home-court-robot#quick-start
- Technical guide: https://github.com/shoujiki-panman/rdk-x5-home-court-robot/blob/main/docs/stage3/technical-guide.md
- Benchmark: https://github.com/shoujiki-panman/rdk-x5-home-court-robot/blob/main/docs/stage3/benchmark.md
- [Stage 1](https://github.com/shoujiki-panman/rdk-x5-home-court-robot/blob/main/docs/stage1/README.md) · [Stage 2](https://github.com/shoujiki-panman/rdk-x5-home-court-robot/blob/main/docs/stage2/proposal.md)

## Known Limitations and Safety

A full trial with the robot turning and showing the face was not recorded before the deadline; see the technical guide for what was verified on the hardware. The robot is limp until its head is touched. Another touch, or 1.2 s without a signed command, releases the motors. Only the head turns, 16° to each side. The dialogue needs the internet and speaks Japanese. The Stage 2 plan changed: the judge no longer walks, the printed body and the judge's chair are not in this version, and recognising objects as evidence is not in this version.

---

I agree that this showcase document may be used by the Robotics Dream Keeper Challenge organizers for program promotion, judging, and archives as described in the official README.
