"""Private local audit adapted from the CARDIUM Week 1–2 notebook.
Return aggregate image statistics only. Never write contact sheets or rows.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from pair_overlap import observed_counts

LABELS = {"CHD": 1, "Non_CHD": 0}


def build_manifest(flat_root: Path) -> pd.DataFrame:
    """One row per image in CARDIUM_dataset/{CHD,Non_CHD}/<pid>/<k>_<pid>.png."""
    rows = []
    for cls, y in LABELS.items():
        d = Path(flat_root) / cls
        if not d.exists():
            raise FileNotFoundError(d)
        for pdir in sorted(p for p in d.iterdir() if p.is_dir()):
            for f in sorted(pdir.glob("*.png")):
                m = re.match(r"(\d+)_", f.name)
                rows.append(
                    {
                        "pid": pdir.name,
                        "label": y,
                        "frame": int(m.group(1)) if m else -1,
                        "path": str(f),
                        "bytes": f.stat().st_size,
                    }
                )
    if not rows:
        raise ValueError("Missing PNG files.")
    df = pd.DataFrame(rows)
    df["img_id"] = df["pid"] + "/" + df["frame"].astype(str)
    return df


def read_folds(fold_root: Path, n_folds: int = 3) -> tuple[pd.DataFrame, list[str]]:
    """Return (pid, label_dir, test_fold) and a list of integrity problems."""
    problems, rec = [], {}
    for k in range(1, n_folds + 1):
        for split in ("train", "test"):
            for cls in LABELS:
                d = Path(fold_root) / f"fold_{k}" / split / cls
                if not d.exists():
                    problems.append(f"missing dir {d}")
                    continue
                for p in d.iterdir():
                    if not p.is_dir():
                        continue
                    r = rec.setdefault(p.name, {"cls": set(), "test": [], "train": []})
                    r["cls"].add(cls)
                    r[split].append(k)
    rows = []
    for pid, r in rec.items():
        if len(r["cls"]) != 1:
            problems.append(f"{pid}: label differs across fold dirs {r['cls']}")
        if len(r["test"]) != 1:
            problems.append(f"{pid}: in {len(r['test'])} test folds {r['test']}")
        overlap = set(r["test"]) & set(r["train"])
        if overlap:
            problems.append(f"{pid}: train AND test in fold {overlap}")
        if len(set(r["test"]) | set(r["train"])) != n_folds:
            problems.append(f"{pid}: not present in every fold (train∪test)")
        rows.append(
            {
                "pid": pid,
                "label_dir": LABELS[min(r["cls"])],
                "test_fold": r["test"][0] if r["test"] else -1,
            }
        )
    return pd.DataFrame(rows), problems


def dhash(img_gray: np.ndarray, size: int = 16) -> int:
    """Difference hash (size*size bits) of a grayscale uint8 array."""
    small = cv2.resize(img_gray, (size + 1, size), interpolation=cv2.INTER_AREA)
    bits = (small[:, 1:] > small[:, :-1]).flatten()
    v = 0
    for b in bits:
        v = (v << 1) | int(b)
    return v


def _popcount64(x: np.ndarray) -> np.ndarray:
    x = x - ((x >> np.uint64(1)) & np.uint64(0x5555555555555555))
    x = (x & np.uint64(0x3333333333333333)) + (
        (x >> np.uint64(2)) & np.uint64(0x3333333333333333)
    )
    x = (x + (x >> np.uint64(4))) & np.uint64(0x0F0F0F0F0F0F0F0F)
    return ((x * np.uint64(0x0101010101010101)) >> np.uint64(56)).astype(np.int64)


def near_duplicate_pairs(
    hashes: list[int], max_hamming: int = 10, n_bits: int = 256, block: int = 512
) -> pd.DataFrame:
    """All pairs (i<j) with Hamming(dhash) <= max_hamming. Hashes up to 256 bits,
    split into 64-bit words. O(N^2) vectorised in blocks."""
    words = n_bits // 64
    H = np.zeros((len(hashes), words), dtype=np.uint64)
    for i, h in enumerate(hashes):
        for w in range(words):
            H[i, w] = np.uint64((h >> (64 * w)) & 0xFFFFFFFFFFFFFFFF)
    out = []
    n = len(H)
    for s in range(0, n, block):
        A = H[s : s + block]
        d = np.zeros((len(A), n), dtype=np.int64)
        for w in range(words):
            d += _popcount64(A[:, None, w] ^ H[None, :, w])
        ii, jj = np.nonzero(d <= max_hamming)
        gi = ii + s
        keep = jj > gi
        out.append(np.stack([gi[keep], jj[keep], d[ii[keep], jj[keep]]], 1))
    arr = np.concatenate(out) if out else np.zeros((0, 3), int)
    return pd.DataFrame(arr, columns=["i", "j", "hamming"])


@dataclass
class MaskCfg:
    thr: int = 12  # gray level separating fan from pure-black background
    min_blob: int = 3000  # blobs smaller than this (text glyphs, markers) are dropped
    close_k: int = 21  # closing kernel to join speckle into one fan
    erode_px: int = 4  # shave the fan rim


# Fixed Voluson on-screen UI zones, as fractions of (W, H): (x0, y0, x1, y1).
# Verify the zones on local images before interpreting the flags.
UI_ZONES = [
    (
        0.83,
        0.00,
        1.00,
        0.27,
    ),  # top-right acquisition parameter block (preset, Hz, depth, gain)
    (0.86, 0.92, 1.00, 1.00),  # bottom-right measurement read-out box
    (0.00, 0.00, 1.00, 0.075),  # top banner
    (0.00, 0.08, 0.02, 0.16),  # left orientation marker
]


def ui_zone_mask(h: int, w: int, zones=UI_ZONES) -> np.ndarray:
    m = np.zeros((h, w), np.uint8)
    for x0, y0, x1, y1 in zones:
        m[int(y0 * h) : math.ceil(y1 * h), int(x0 * w) : math.ceil(x1 * w)] = 1
    return m


def fan_mask(rgb: np.ndarray, cfg: MaskCfg | None = None) -> np.ndarray:
    """Binary mask (uint8 0/1) of the ultrasound sector. Overlay text/markers are
    separate small components and are removed before the hull is taken."""
    cfg = cfg or MaskCfg()
    gray = rgb.max(axis=2)
    b = (gray > cfg.thr).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(b, 8)
    keep = np.zeros(n, bool)
    keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= cfg.min_blob
    b = keep[lab].astype(np.uint8)
    b = cv2.morphologyEx(
        b,
        cv2.MORPH_CLOSE,
        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (cfg.close_k,) * 2),
    )
    n, lab, stats, _ = cv2.connectedComponentsWithStats(b, 8)
    if n <= 1:
        return np.zeros(gray.shape, np.uint8)
    big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    b = (lab == big).astype(np.uint8)
    cnts, _ = cv2.findContours(b, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    hull = cv2.convexHull(np.concatenate(cnts))
    m = np.zeros_like(b)
    cv2.fillConvexPoly(m, hull, 1)
    if cfg.erode_px:
        m = cv2.erode(m, np.ones((2 * cfg.erode_px + 1,) * 2, np.uint8))
    return m & (1 - ui_zone_mask(*m.shape))


def color_masks(rgb: np.ndarray):
    """Pixel masks for (a) yellow overlay (calipers / measurement text),
    (b) Doppler colour (saturated red/blue/orange flow), (c) any saturated colour."""
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    h, s, v = hsv[..., 0].astype(int), hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    sat = (s > 90) & (v > 90)
    yellow = sat & (h >= 22) & (h <= 38)  # OpenCV hue 0-179; yellow ≈ 30
    red = sat & ((h <= 12) | (h >= 165))
    blue = sat & (h >= 95) & (h <= 130)
    return yellow.astype(np.uint8), (red | blue).astype(np.uint8), sat.astype(np.uint8)


def thin_part(mask: np.ndarray, k: int = 5, max_comp: int = 600) -> np.ndarray:
    """Thin, small strokes = calipers / dotted lines / glyphs. Pixels that vanish under
    morphological opening AND belong to a small connected component of the original
    mask (filled Doppler blobs are large, so their ragged edges are excluded)."""
    opened = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    thin = mask & (1 - opened)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    small = np.zeros(n, bool)
    small[1:] = stats[1:, cv2.CC_STAT_AREA] <= max_comp
    return (thin & small[lab]).astype(np.uint8)


def image_flags(path):
    data = Path(path).read_bytes()
    bgr = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError("Undecodable PNG. Review the source locally.")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    fan = fan_mask(rgb)
    yellow, doppler, _ = color_masks(rgb)
    h, w = fan.shape
    readout = yellow[int(0.92 * h) :, int(0.86 * w) :]
    return {
        "digest": hashlib.sha256(data).digest(),
        "dhash": dhash(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)),
        "caliper": bool((thin_part(yellow) & fan).sum() >= 20 or readout.sum() >= 40),
        "doppler": bool((doppler & fan).sum() / max(fan.sum(), 1) >= 0.005),
    }


def audit(flat, fold_root):
    man = build_manifest(flat)
    folds, issues = read_folds(fold_root)
    if issues or folds.empty or man.empty:
        raise ValueError("Missing or inconsistent split folders.")
    labels = man[["pid", "label"]].drop_duplicates()
    if labels.pid.duplicated().any() or set(labels.label) != {0, 1}:
        raise ValueError("Inconsistent class assignments.")
    check = labels.merge(folds, how="outer", on="pid")
    if not check.label.eq(check.label_dir).all() or set(check.test_fold) != {1, 2, 3}:
        raise ValueError("Patient, class or test fold mismatch.")
    df = man.merge(folds, on="pid", validate="many_to_one").reset_index(drop=True)
    df = df.join(pd.DataFrame([image_flags(p) for p in df.path]))
    matches = df.groupby("digest").pid.agg(["size", "nunique"])
    near = near_duplicate_pairs(df.dhash.tolist())
    owners = df.pid.to_numpy()
    cross = near[owners[near.i] != owners[near.j]]

    def differences(col):
        v = df[col].to_numpy()
        return int((v[cross.i] != v[cross.j]).sum())

    test_folds = df.test_fold.to_numpy()
    classes = df.label.to_numpy()
    digests = df.digest.to_numpy()
    overlap = observed_counts(
        (
            bool(test_folds[i] != test_folds[j]),
            bool(classes[i] != classes[j]),
            bool(digests[i] == digests[j]),
        )
        for i, j in zip(cross.i, cross.j, strict=True)
    )

    kept = df.drop_duplicates(["pid", "digest"])
    patient = kept.groupby("pid").agg(
        label=("label", "first"), caliper=("caliper", "max"), doppler=("doppler", "max")
    )

    def rates(frame):
        return {
            k: {
                c: round(float(frame.loc[frame.label == y, k].mean()), 3)
                for c, y in LABELS.items()
            }
            for k in ["caliper", "doppler"]
        }

    return {
        "images": len(df),
        "patients": len(labels),
        "exact_groups": int((matches["size"] > 1).sum()),
        "exact_cross_patient_groups": int((matches["nunique"] > 1).sum()),
        "similar_pairs": len(near),
        "cross_patient_pairs": len(cross),
        "cross_patient_different_fold": differences("test_fold"),
        "cross_patient_different_label": differences("label"),
        "cross_patient_overlap": overlap,
        "image_flags": rates(kept),
        "patient_flags": rates(patient),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("flat", type=Path)
    cli.add_argument("fold_root", type=Path)
    args = cli.parse_args()
    try:
        print(json.dumps(audit(args.flat, args.fold_root), indent=2))
    except (ValueError, OSError, cv2.error, KeyError, OverflowError):
        cli.exit(
            1,
            "Input audit stopped. Check local folders, class assignments, folds and PNG files.\n",
        )
