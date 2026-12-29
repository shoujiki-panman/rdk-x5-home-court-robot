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


## Additional 60-second RDK X5 measurement, 29 December

The launcher saved [this raw run](../../evidence/stage3/benchmark-20261229-181931.json), identified in the measurement file as `during a trial`. The launcher's measurement starts on the robot's first armed status; the recording must separately confirm which portions overlapped the actual trial.

| Model | Results | Result rate | Covered | Longest gap | Capture to result |
| --- | ---: | ---: | ---: | ---: | --- |
| Body | 901 | 15.0/s | 60.0 s | 89 ms | median 455.91 ms, p95 466.7 ms |
| Face landmarks | 900 | 15.0/s | 59.9 s | 91 ms | median 461.79 ms, p95 474.24 ms |

CPU 14.7%, BPU 8.0%; both streams met the benchmark's continuity criterion. The body node reported median inference 10.0 ms (p95 15.0 ms). The face node reported zeros; this is not evidence of zero inference latency. Capture-to-result uses the timestamps in the ROS messages; it is not verified mouth-to-motion latency. This JSON does not measure tracking accuracy, robot motion or conversation quality.

## Filming trial, 29 December, 19:55 JST arming

[Raw 60-second measurement](../../evidence/stage3/benchmark-20261229-185659.json): both pipelines published 900 results at 15.0/s, covered 59.9 s, longest gaps 87 ms and 89 ms. CPU 13.7%, BPU 8.2%; body median inference 10 ms (p95 15 ms). The face inference field reports zero and must not be presented as measured model inference time. In a separate five-second diagnostics-only sample after the trial, 76 face boxes were available but no 106-point landmarks. Face presence is usable for positioning, whereas landmark-based early hints remain unverified on the hardware.

## Latest arming trial (29 December, 20:49 JST)

[Raw aggregate](../../evidence/stage3/benchmark-20261229-194911.json): 879 body and 878 face results, both 15.0/s and 58.5 seconds covered; CPU 13.8%, BPU 7.7%. Body inference median 10 ms, p95 15 ms. The face timing field was zero and is not a valid inference measurement. The launcher starts this measurement on arming, not on a proven full game; video evidence is separate.
