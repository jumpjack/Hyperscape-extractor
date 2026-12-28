import argparse
import gzip
import json
import struct
from pathlib import Path

import numpy as np


def f32(bits):
    return np.float32(
        struct.unpack("<f", struct.pack("<I", bits))[0]
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    raw = args.input.read_bytes()
    b = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw

    if len(b) < 16:
        raise ValueError("File is too short for an SPZ header.")

    magic, version, n, degree, frac, flags, reserved = (
        struct.unpack_from("<4sIIBBBB", b)
    )

    if not (
        magic == b"NGSP"
        and version == 2
        and degree == 3
        and flags == 0x0C
    ):
        raise ValueError(
            "Unsupported layout: "
            f"magic={magic!r}, version={version}, "
            f"degree={degree}, flags=0x{flags:02X}"
        )

    # Per point: position 9, alpha 1, color 3,
    # scale 3, rotation 3, SH 45 bytes.
    expected_size = 16 + n * 64
    if len(b) != expected_size:
        raise ValueError(
            f"Unexpected payload size: {len(b)}; "
            f"expected {expected_size}"
        )

    offset = 16

    def take(count):
        nonlocal offset
        a = np.frombuffer(
            b, dtype=np.uint8, count=count, offset=offset
        )
        offset += count
        return a

    # Signed 24-bit fixed-point positions.
    p = take(n * 9).reshape(n, 3, 3).astype(np.int32)
    pos = p[:, :, 0] | (p[:, :, 1] << 8) | (p[:, :, 2] << 16)
    pos = (
        ((pos ^ 0x800000) - 0x800000).astype(np.float32)
        / np.float32(1 << frac)
    )

    alpha = take(n).astype(np.float32) / np.float32(255)
    with np.errstate(divide="ignore"):
        opacity = np.log(alpha / (1 - alpha))

    colors = (
        take(n * 3).reshape(n, 3).astype(np.float32)
        / np.float32(255)
        - np.float32(0.5)
    ) / np.float32(0.15)

    scales = (
        take(n * 3).reshape(n, 3).astype(np.float32)
        / np.float32(16)
        - np.float32(10)
    )

    # Hyperscape axis-angle bytes -> quaternion, wxyz.
    r = take(n * 3).reshape(n, 3).astype(np.float32)
    axis = r * f32(0x3CC9D9B4) + f32(0xC0490FDB)
    angle = np.linalg.norm(axis, axis=1)

    ratio = np.zeros(n, dtype=np.float32)
    small = angle < f32(0x358637BD)
    np.divide(
        np.sin(angle / 2),
        angle,
        out=ratio,
        where=~small,
    )

    xyz = axis * ratio[:, None]
    w = np.cos(angle / 2)
    w[small] = 1
    rot = np.column_stack((w, xyz))

    # Packed SH is arranged as three channels,
    # each containing n * 15 coefficients.
    shraw = take(n * 45).reshape(3, n, 15).astype(np.float32)
    y, u, v = (shraw - np.float32(128)) / np.float32(128)

    sh = np.stack(
        (
            y + v * f32(0x3FC9930C),
            y + u * f32(0xBE3FCB92) + v * f32(0xBEEFAACE),
            y + u * f32(0x3FED844D),
        ),
        axis=1,
    )
    sh = (sh - np.float32(0.5)) / f32(0x3E906EBB)

    if offset != len(b):
        raise ValueError("Unconsumed payload bytes.")

    a = np.column_stack(
        (
            pos,
            np.zeros((n, 3), dtype=np.float32),
            colors,
            sh.reshape(n, 45),
            opacity,
            scales,
            rot,
        )
    ).astype("<f4")

    if np.isnan(a).any():
        raise ValueError("NaN found in decoded values.")
    if not np.allclose(
        np.linalg.norm(rot, axis=1), 1, atol=1e-5
    ):
        raise ValueError("Invalid quaternion lengths.")

    names = (
        ["x", "y", "z", "nx", "ny", "nz"]
        + [f"f_dc_{i}" for i in range(3)]
        + [f"f_rest_{i}" for i in range(45)]
        + ["opacity"]
        + [f"scale_{i}" for i in range(3)]
        + [f"rot_{i}" for i in range(4)]
    )

    out = args.output or args.input.with_name(
        args.input.stem + "_hyperscape_decoded.ply"
    )
    header = (
        "ply\n"
        "format binary_little_endian 1.0\n"
        "comment Hyperscape flags 0x0c; original axes preserved\n"
        f"element vertex {n}\n"
        + "".join(f"property float {name}\n" for name in names)
        + "end_header\n"
    )

    with out.open("wb") as f:
        f.write(header.encode("ascii"))
        f.write(a.tobytes())

    print(json.dumps({
        "output": str(out.resolve()),
        "points": n,
        "bytes": out.stat().st_size,
        "flags": flags,
        "rotation_norm_max_error": float(
            np.max(np.abs(np.linalg.norm(rot, axis=1) - 1))
        ),
        "infinite_opacity_count": int(np.isinf(opacity).sum()),
    }, indent=2))


if __name__ == "__main__":
    main()
