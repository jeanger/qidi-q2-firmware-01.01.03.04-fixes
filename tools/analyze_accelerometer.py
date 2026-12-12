#!/usr/bin/env python3
"""Verify and analyze the original Q2 measurement files, without printer access."""
import argparse
import csv
import hashlib
import math
import statistics
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "evidence" / "accelerometer"
CAPTURES = ("lis2dw-20261211_221853.csv", "lis2dw-20261211_230013.csv")
SPECTRA = ("calibration_data_x_20261211_230157.csv",
           "calibration_data_y_20261211_230157.csv")


def read_csv(name):
    with (DATA / name).open(newline="", encoding="ascii") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = [list(map(float, row)) for row in reader]
    if not rows or any(len(row) != len(header) or
                       not all(math.isfinite(x) for x in row) for row in rows):
        raise ValueError(f"Invalid numeric data: {name}")
    return header, rows


def verify():
    hashes = {}
    for line in (DATA / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        hashes[name] = digest
    if set(hashes) != set(CAPTURES + SPECTRA):
        raise ValueError("Unexpected checksum manifest entries")
    for name, digest in hashes.items():
        if hashlib.sha256((DATA / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Checksum mismatch: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plots", type=Path, help="Optional SVG output directory (matplotlib required)")
    args = parser.parse_args()
    verify()
    intervals = []
    spectra = []
    for label, name in zip(("Original", "Patched"), CAPTURES):
        header, rows = read_csv(name)
        if header != ["#time", "accel_x", "accel_y", "accel_z"]:
            raise ValueError("Unexpected capture header")
        times = [r[0] for r in rows]
        dt = [(b-a)*1000 for a,b in zip(times,times[1:])]
        if not dt or min(dt) <= 0:
            raise ValueError("Non-increasing sample timestamps")
        span = times[-1]-times[0]
        print(f"{label}: {len(times)} samples, {span:.6f} s, "
              f"{len(dt)/span:.4f} Hz")
        print(f"  Interval min/median/max: {min(dt):.3f}/"
              f"{statistics.median(dt):.3f}/{max(dt):.3f} ms; "
              f"population SD: {statistics.pstdev(dt)*1000:.3f} us")
        intervals.append((label, dt))
    for axis, name in zip(("X", "Y"), SPECTRA):
        header, rows = read_csv(name)
        freq = header.index("freq")
        total = header.index("psd_xyz")
        driven = header.index("psd_" + axis.lower())
        print(f"{axis} excitation: combined PSD peak "
              f"{max(rows,key=lambda r:r[total])[freq]:.1f} Hz; "
              f"driven-axis peak {max(rows,key=lambda r:r[driven])[freq]:.1f} Hz")
        spectra.append((axis, [r[freq] for r in rows], [r[total] for r in rows]))
    if args.plots:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        args.plots.mkdir(parents=True, exist_ok=True)
        for label, dt in intervals:
            fig, ax = plt.subplots(figsize=(9, 4))
            ax.plot(range(1, len(dt)+1), dt, linewidth=.7)
            ax.axhline(.625, linestyle="--", label="1600 Hz nominal interval")
            ax.set(xlabel="Sample interval index", ylabel="Interval (ms)",
                   title=f"{label} firmware: exported timestamp intervals")
            ax.legend()
            fig.tight_layout()
            fig.savefig(args.plots / f"intervals-{label.lower()}.svg")
            plt.close(fig)
        fig, ax = plt.subplots(figsize=(9, 4))
        for axis, freq, psd in spectra:
            ax.plot(freq, psd, label=f"{axis} excitation")
        ax.set(xlabel="Frequency (Hz)", ylabel="Combined PSD (exported units)",
               title="Post-patch resonance calibration")
        ax.legend()
        fig.tight_layout()
        fig.savefig(args.plots / "resonance-post-patch.svg")
        plt.close(fig)


if __name__ == "__main__":
    main()
