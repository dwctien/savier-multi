"""Is SDXL's fp16 variant bit-identical to the fp32 weights cast to fp16 (what the paper's SDXLGen ran with)?

Streams every tensor of the fp32 and fp16 files with HTTP range requests and compares them: ~20 GB of network,
nothing written to disk, CPU only (fine on the HPC login node, ~30 min). Exit 0 iff every tensor matches.

    python scripts/check_sdxl_fp16.py                 # all of unet, text_encoder, text_encoder_2
    python scripts/check_sdxl_fp16.py --sample 12     # quick: 12 random small tensors per file
"""
from __future__ import annotations

import argparse
import json
import random
import struct
import sys
import time
import urllib.request

import numpy as np

REV = "main"
BASE = "https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/resolve/{rev}/"
PAIRS = [("text_encoder/model.safetensors", "text_encoder/model.fp16.safetensors"),
         ("text_encoder_2/model.safetensors", "text_encoder_2/model.fp16.safetensors"),
         ("unet/diffusion_pytorch_model.safetensors", "unet/diffusion_pytorch_model.fp16.safetensors")]


def get(url: str, a: int, b: int, tries: int = 5) -> bytes:
    for t in range(tries):
        try:
            req = urllib.request.Request(url, headers={"Range": f"bytes={a}-{b - 1}"})
            data = urllib.request.urlopen(req, timeout=120).read()
            if len(data) == b - a:
                return data
        except OSError as exc:
            print(f"   retry {t + 1}: {exc}", flush=True)
        time.sleep(2 ** t)
    raise RuntimeError(f"range {a}-{b} of {url} failed")


def header(url: str):
    n = struct.unpack("<Q", get(url, 0, 8))[0]
    h = json.loads(get(url, 8, 8 + n)); h.pop("__metadata__", None)
    return h, 8 + n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=0, help="only N random tensors (< 40 MB) per file")
    ap.add_argument("--revision", default=REV)
    a = ap.parse_args()
    base = BASE.format(rev=a.revision)
    bad = 0
    for f32, f16 in PAIRS:
        h32, o32 = header(base + f32); h16, o16 = header(base + f16)
        if set(h32) != set(h16):
            print(f"{f32}: tensor names differ ({len(set(h32) ^ set(h16))})"); bad += 1; continue
        keys = sorted(h32)
        if a.sample:
            small = [k for k in keys if h32[k]["data_offsets"][1] - h32[k]["data_offsets"][0] < 40e6]
            keys = random.Random(0).sample(small, min(a.sample, len(small)))
        n_el = n_diff = 0; t0 = time.time()
        for i, k in enumerate(keys):
            if h32[k]["dtype"] != "F32" or h16[k]["dtype"] != "F16" or h32[k]["shape"] != h16[k]["shape"]:
                print(f"   {k}: dtype/shape {h32[k]['dtype']}{h32[k]['shape']} vs {h16[k]['dtype']}{h16[k]['shape']}"); bad += 1; continue
            x = np.frombuffer(get(base + f32, o32 + h32[k]["data_offsets"][0], o32 + h32[k]["data_offsets"][1]), np.float32)
            y = np.frombuffer(get(base + f16, o16 + h16[k]["data_offsets"][0], o16 + h16[k]["data_offsets"][1]), np.float16)
            d = int((x.astype(np.float16).view(np.uint16) != y.view(np.uint16)).sum())
            n_el += x.size; n_diff += d
            if d:
                print(f"   DIFF {k}: {d}/{x.size} elements"); bad += 1
            if (i + 1) % 200 == 0:
                print(f"   {f32}: {i + 1}/{len(keys)} tensors, {time.time() - t0:.0f}s", flush=True)
        print(f"{f32}: {len(keys)} tensors, {n_el} elements, {n_diff} differ", flush=True)
    print("RESULT:", "IDENTICAL" if bad == 0 else f"{bad} PROBLEMS", "(sampled)" if a.sample else "(all tensors)")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
