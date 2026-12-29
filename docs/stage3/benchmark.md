# Benchmark

Measured on 28 December 2026 on my RDK X5 (RDK OS 3.5.0, TogetheROS.Bot Humble) with `scripts/benchmark.py --seconds 60`. The camera and both models were running, but the players were mostly out of view, so this is **not yet a run during a trial**. No figure from another model, board or document is used here.

Run this on the RDK X5 while two people play a trial:

```sh
source /opt/tros/humble/setup.bash
python3 scripts/benchmark.py --seconds 60 --label "during a trial"
```

It listens to both models for 60 s and reports the result rate, the BPU inference time that the TROS nodes attach to each result, the time from capture to result, the longest gap, and the CPU and BPU load. The run counts as continuous only if neither model paused for 1 s. The raw result is saved in `evidence/stage3/`. It contains no image and no landmark.

| Model (BPU) | Input | Result rate | BPU inference | Capture to result | Longest gap |
| --- | --- | --- | --- | --- | --- |
| `multitask_body_head_face_hand_kps_960x544` | 960 × 544 | 15.0 /s | median 9.0 ms, p95 14.0 ms | median 1033.6 ms, p95 1036.5 ms (see note) | 82 ms |
| `faceLandmark106pts` | face crop | 15.0 /s | not reported in this run | median 1035.9 ms, p95 1041.9 ms (see note) | 85 ms |

Board load during the same 60 s: CPU 11.9 %, BPU 6.7 %. Neither model paused for 1 s, so the run counts as continuous.

**Note on capture to result.** The board's own log showed a steady "comm delay" of about 1012 ms during this run, and about 305 ms later the same night after the board joined Wi-Fi. A steady offset like this points to a clock difference between the capture timestamp and the board clock rather than one second of real processing. I have not confirmed this, so the figure is reported as measured.

Behaviour, 10 tries each, with adults:

| Test | Result |
| --- | --- |
| The other player interrupts → the judge calls for silence | not measured before the deadline |
| The right player speaks → no false call | not measured before the deadline |
| Both stay silent with background noise → no false call | not measured before the deadline |
| Wi-Fi is cut → the robot goes limp, time | not measured before the deadline |
