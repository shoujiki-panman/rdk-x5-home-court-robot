import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("benchmark", Path(__file__).parents[1] / "scripts/benchmark.py")
benchmark = importlib.util.module_from_spec(spec)
spec.loader.exec_module(benchmark)


class Benchmark(unittest.TestCase):
    def test_steady_stream(self):
        r = benchmark.summary([i / 25 for i in range(1500)], [7.0] * 1500, [40.0] * 1500, 60)
        self.assertEqual((r["fps"], r["longest_gap_ms"], r["continuous"]), (25.0, 40, True))
        self.assertEqual(r["bpu_infer_ms"], {"median": 7.0, "p95": 7.0})

    def test_a_pause_or_an_early_stop_is_not_continuous(self):
        pause = [i / 25 for i in range(700)] + [30 + i / 25 for i in range(760)]
        self.assertFalse(benchmark.summary(pause, [], [], 60)["continuous"])
        self.assertFalse(benchmark.summary([i / 25 for i in range(700)], [], [], 60)["continuous"])
        self.assertEqual(benchmark.summary([], [], [], 60)["fps"], 0.0)

    def test_cpu_and_table(self):
        self.assertEqual(benchmark.load([30, 0, 20, 140, 10, 0, 0, 0], [0] * 8), 25.0)
        r = benchmark.summary([0, .5], [], [], 60)
        self.assertIn("not reported", benchmark.table({"body": r, "face": benchmark.summary([], [], [], 60)}))


if __name__ == "__main__":
    unittest.main()
