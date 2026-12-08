"""Measure seeded, bounded workloads. Launch as python -m validation.performance."""

import argparse
import json
import os
import platform
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path
from time import perf_counter


def run(rows):
    import numpy as np
    import pandas as pd

    from axiom_ml_audit.engine import audit
    from axiom_ml_audit.ingest import read_table
    from axiom_ml_audit.model import Options, Report
    from axiom_ml_audit.overlap import overlap
    from axiom_ml_audit.profile import profile
    from axiom_ml_audit.shift import compare
    from axiom_ml_audit.target import associations

    rng = np.random.default_rng(903)
    raw = (
        pd.DataFrame(
            {
                "signal": rng.normal(size=rows),
                "site": rng.integers(8, size=rows),
                "label": rng.integers(2, size=rows),
            }
        )
        .to_csv(index=False)
        .encode()
    )
    result = {"rows": rows, "csv_bytes": len(raw)}

    def timed(key, fn, *args):
        start = perf_counter()
        value = fn(*args)
        result[key] = round(perf_counter() - start, 5)
        return value

    frame = timed("load_s", read_table, "fixture.csv", raw)
    train, test = frame.iloc[: 4 * rows // 5], frame.iloc[4 * rows // 5 :]
    opt = Options(target="label")
    r = Report()
    timed("training_profile_s", profile, train, opt)
    timed("target_s", associations, train, opt, r)
    timed("overlap_s", overlap, train, test, opt, r)
    timed("shift_s", compare, train, test, opt, r)
    timed("full_audit_s", audit, train, test, opt)
    lines = min(rows // 10, 900)
    source = "\n".join(f"model{i}.fit(X_train,y_train)" for i in range(lines)).encode()
    result["source_lines"] = lines
    timed("source_s", audit, None, None, None, ("generated.py", source))
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
                (name, ctypes.c_size_t)
                for name in ("peak", "current", "a", "b", "c", "d", "e", "f")
            ]

        c = Counters()
        kernel = ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        ctypes.windll.psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(Counters),
            wintypes.DWORD,
        ]
        if ctypes.windll.psapi.GetProcessMemoryInfo(
            kernel.GetCurrentProcess(), ctypes.byref(c), ctypes.sizeof(c)
        ):
            result["peak_working_set_mib"] = round(c.peak / 1024**2, 1)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--rows", type=int, choices=[1000, 10000, 100000])
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    if args.rows:
        print(json.dumps(run(args.rows)))
    else:
        records = [
            json.loads(
                subprocess.check_output(
                    [sys.executable, "-m", "validation.performance", "--rows", str(n)]
                )
            )
            for n in [1000, 10000, 100000]
        ]
        data = dict(
            cpu=platform.processor(),
            logical_cpus=os.cpu_count(),
            platform=platform.platform(),
            python=platform.python_version(),
            packages={
                p: version(p) for p in ["pandas", "numpy", "scipy", "scikit-learn"]
            },
            seed=903,
            runs=records,
        )
        print(json.dumps(data, indent=2))
        if args.output:
            args.output.write_text(json.dumps(data, indent=2), encoding="utf8")
