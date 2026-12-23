#!/usr/bin/env python3
"""Unit tests for the iperf throughput parsing in log_parser.py (no database).

    python3 tests/unit_log_parser.py

Production 2026-12-22: in work order 5101-261001045 a 2.4G iperf run with "Connection reset by peer" printed a wrapped
64-bit counter ("[SUM] 23.00-24.00 sec  17592186044416 MBytes  147573952589676 Mbits/sec"); the parser averaged it in and
one unit's avg_24g of 1.55e12 Mbps pushed the Trend page's 2.4G number to 451966856 (all work orders: 19995513).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "dockerup-essential"))
import log_parser as P  # noqa: E402

results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(f"{'ok  ' if cond else 'FAIL'} {name}" + (f" — {detail}" if detail and not cond else ""))


def band_log(band, values, glitch_at=None):
    lines = [f"Starting {band} Band Test"]
    for i, v in enumerate(values):
        if glitch_at == i:
            lines += ["tcp write failed: Connection reset by peer",
                      f"[  1] {i}.00-{i}.71 sec  17592186044416 MBytes  208914335085932 Mbits/sec",
                      f"[SUM] {i}.00-{i + 1}.00 sec  17592186044416 MBytes  147573952589676 Mbits/sec"]
        else:
            lines.append(f"[SUM] {i}.00-{i + 1}.00 sec  {v / 8:.3f} MBytes  {v:.3f} Mbits/sec")
    lines.append(f"[SUM] 0.00-{len(values)}.00 sec  100.0 MBytes  {values[-1]:.3f} Mbits/sec")
    return lines


# 30 one-second samples of 20 Mbits/sec; the first 15 s are warm-up and skipped
normal = P.parse_log("\n".join(band_log("2.4G", [20.0] * 30) + band_log("5G", [90.0] * 30)))
check("normal log: 2.4G average 20", normal["avg_24g"] == 20.0, normal["avg_24g"])
check("normal log: 15 samples after warm-up", normal["samples_24g"] == 15, normal["samples_24g"])
check("normal log: 5G average 90", normal["avg_5g"] == 90.0, normal["avg_5g"])

glitch = P.parse_log("\n".join(band_log("2.4G", [20.0] * 30, glitch_at=23) + band_log("5G", [90.0] * 30)))
check("wrapped counter dropped: 2.4G average stays 20", glitch["avg_24g"] == 20.0, glitch["avg_24g"])
check("wrapped counter dropped: max 20", glitch["max_24g"] == 20.0, glitch["max_24g"])
check("wrapped counter dropped: 14 samples", glitch["samples_24g"] == 14, glitch["samples_24g"])
check("5G untouched by the 2.4G glitch", glitch["avg_5g"] == 90.0, glitch["avg_5g"])

edge = P.parse_log("\n".join(["Starting 5G Band Test",
                              "[SUM] 20.00-21.00 sec  1192 MBytes  10000 Mbits/sec",
                              "[SUM] 21.00-22.00 sec  1192 MBytes  10001 Mbits/sec"]))
check("ceiling: exactly 10000 Mbits/sec is kept, above it dropped", edge["samples_5g"] == 1 and edge["max_5g"] == 10000.0,
      (edge["samples_5g"], edge["max_5g"]))

print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
