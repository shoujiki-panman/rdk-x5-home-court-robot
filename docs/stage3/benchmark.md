# Benchmark

**Not measured yet.** No figure from another model, board or document is used here.

Run this on the RDK X5 while two people play a trial:

```sh
source /opt/tros/humble/setup.bash
python3 scripts/benchmark.py --seconds 60 --label "during a trial"
```

It listens to both models for 60 s and reports the result rate, the BPU inference time that the TROS nodes attach to each result, the time from capture to result, the longest gap, and the CPU and BPU load. The run counts as continuous only if neither model paused for 1 s. The raw result is saved in `evidence/stage3/`. It contains no image and no landmark.

| Model (BPU) | Input | Result rate | BPU inference | Capture to result | Longest gap |
| --- | --- | --- | --- | --- | --- |
| `multitask_body_head_face_hand_kps_960x544` | 960 × 544 | to be measured | to be measured | to be measured | to be measured |
| `faceLandmark106pts` | face crop | to be measured | to be measured | to be measured | to be measured |

Behaviour, 10 tries each, with adults:

| Test | Result |
| --- | --- |
| The other player interrupts → the judge calls for silence | to be measured |
| The right player speaks → no false call | to be measured |
| Both stay silent with background noise → no false call | to be measured |
| Wi-Fi is cut → the robot goes limp, time | to be measured |
