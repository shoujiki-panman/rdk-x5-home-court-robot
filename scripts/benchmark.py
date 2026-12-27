#!/usr/bin/env python3
"""Measure the two BPU models while a trial is running. Run on the RDK X5, next to the live graph.

    source /opt/tros/humble/setup.bash
    python3 scripts/benchmark.py --seconds 60 --label "during a trial"

Reads the timing that the TROS nodes attach to every result, so nothing is estimated.
No image, landmark or name is stored.
"""
import argparse
import glob
import json
import platform
import statistics
import time
from pathlib import Path

TOPICS = {
    "body": ("/hobot_mono2d_body_detection", "multitask_body_head_face_hand_kps_960x544"),
    "face": ("/hobot_face_landmarks_detection", "faceLandmark106pts"),
}


def summary(arrivals, infer, delays, seconds):
    """Rates from arrival times (s), BPU inference (ms) and capture-to-result (ms)."""
    if len(arrivals) < 2:
        return {"messages": len(arrivals), "fps": 0.0}
    gaps = [b - a for a, b in zip(arrivals, arrivals[1:])]
    out = {
        "messages": len(arrivals),
        "fps": round((len(arrivals) - 1) / (arrivals[-1] - arrivals[0]), 1),
        "longest_gap_ms": round(max(gaps) * 1000),
        "covered_s": round(arrivals[-1] - arrivals[0], 1),
        "continuous": max(gaps) < 1 and arrivals[-1] - arrivals[0] > seconds * .95,
    }
    for name, values in (("bpu_infer_ms", infer), ("capture_to_result_ms", delays)):
        if values:
            ordered = sorted(values)
            out[name] = {"median": round(statistics.median(ordered), 2),
                         "p95": round(ordered[min(len(ordered) - 1, int(len(ordered) * .95))], 2)}
    return out


def load(now, before):
    """CPU use in percent between two readings of /proc/stat."""
    total = sum(now) - sum(before)
    idle = now[3] + now[4] - before[3] - before[4]
    return round(100 * (total - idle) / total, 1) if total else 0.0


def cpu_times():
    return [int(v) for v in Path("/proc/stat").read_text().splitlines()[0].split()[1:9]]


def bpu_ratio():
    for path in glob.glob("/sys/devices/system/bpu/bpu*/ratio") + glob.glob("/sys/devices/system/bpu/ratio"):
        try:
            return int(Path(path).read_text().split()[0])
        except (OSError, ValueError, IndexError):
            continue
    return None


def table(results):
    lines = ["| Model (BPU) | Result rate | BPU inference, median / p95 | Capture to result, median / p95 | Longest gap |",
             "| --- | --- | --- | --- | --- |"]
    for kind, (_, model) in TOPICS.items():
        r = results[kind]
        pair = lambda key: f"{r[key]['median']} / {r[key]['p95']} ms" if key in r else "not reported"
        gap = f"{r['longest_gap_ms']} ms" if "longest_gap_ms" in r else "–"
        lines.append(f"| `{model}` | {r['fps']} FPS | {pair('bpu_infer_ms')} | {pair('capture_to_result_ms')} | {gap} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--label", default="")
    parser.add_argument("--out", default="evidence/stage3")
    args = parser.parse_args()
    import rclpy
    from ai_msgs.msg import PerceptionTargets
    from rclpy.qos import QoSProfile, ReliabilityPolicy
    rclpy.init()
    node = rclpy.create_node("court_benchmark")
    data = {k: {"arrivals": [], "infer": [], "delays": []} for k in TOPICS}

    def receive(kind, msg):
        d = data[kind]
        d["arrivals"].append(time.monotonic())
        # The face message also carries the body model's timing, so match the model name.
        d["infer"] += [p.time_ms_duration for p in msg.perfs
                       if p.type == TOPICS[kind][1] + "_predict_infer"]
        delay = (time.time() - msg.header.stamp.sec - msg.header.stamp.nanosec / 1e9) * 1000
        if 0 < delay < 5000:  # Skipped when the camera uses another clock.
            d["delays"].append(delay)

    qos = QoSProfile(depth=5, reliability=ReliabilityPolicy.BEST_EFFORT)
    for kind, (topic, _) in TOPICS.items():
        node.create_subscription(PerceptionTargets, topic, lambda m, k=kind: receive(k, m), qos)
    print(f"Measuring for {args.seconds} s. Keep both players in view.", flush=True)
    bpu, before, end = [], cpu_times(), time.monotonic() + args.seconds
    sample = 0
    while time.monotonic() < end:
        rclpy.spin_once(node, timeout_sec=.05)
        if time.monotonic() > sample:
            sample = time.monotonic() + 1
            ratio = bpu_ratio()
            if ratio is not None:
                bpu.append(ratio)
    results = {k: summary(d["arrivals"], d["infer"], d["delays"], args.seconds) for k, d in data.items()}
    report = {"label": args.label, "date": time.strftime("%Y-%m-%d %H:%M %Z"), "seconds": args.seconds,
              "kernel": platform.release(), "cpu_percent": load(cpu_times(), before),
              "bpu_percent": round(statistics.mean(bpu), 1) if bpu else None, "models": results}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / time.strftime("benchmark-%Y%m%d-%H%M%S.json")
    path.write_text(json.dumps(report, indent=2) + "\n")
    print(table(results))
    print(f"\nCPU {report['cpu_percent']} %, BPU {report['bpu_percent']} %. Saved {path}")
    ok = all(r.get("continuous") for r in results.values())
    print("Both models ran without a gap of 1 s or more." if ok else "NOT continuous: check that two faces were in view, then repeat.")
    node.destroy_node()
    rclpy.shutdown()
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
