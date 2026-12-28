import json
from pathlib import Path

import frida
import numpy as np

TARGET_POINTS = 391264
OUTPUT_NAME = "native_decoded"

OUT = Path(__file__).resolve().parent / "captures"
OUT.mkdir(exist_ok=True)

device = frida.get_usb_device(timeout=10)
process = next(
    (
        p for p in device.enumerate_processes()
        if "hyperscape" in p.name.lower()
    ),
    None,
)
if process is None:
    raise RuntimeError("Open Hyperscape first.")

session = device.attach(process.pid)

js = r"""
const m = Process.getModuleByName("libConstellusUnityPlugin.so");
const symbol =
    "_ZN10hyperscape3spz15unpackGaussiansERKNS0_15PackedGaussiansE";
const e = m.enumerateExports().find(e => e.name === symbol);
if (!e)
    throw new Error("Native unpack symbol not found.");

let done = false;
let busy = false;

Interceptor.attach(e.address, {
    onEnter(args) {
        // ARM64 indirect result pointer for this inspected function.
        this.result = this.context.x8;
    },

    onLeave() {
        if (done || busy)
            return;

        try {
            const p = this.result;
            const n = p.readU32();
            if (n !== __TARGET_POINTS__)
                return;

            const specs = [
                ["positions", 0x10, n * 3],
                ["scales",    0x28, n * 3],
                ["rotations", 0x40, n * 4],
                ["alphas",    0x58, n],
                ["colors",    0x70, n * 3],
                ["sh",        0x88, n * 45]
            ];

            for (const [name, offset, count] of specs) {
                const start = p.add(offset).readPointer();
                const end = p.add(offset + 8).readPointer();
                if (!end.sub(start).equals(ptr(count * 4)))
                    throw new Error(
                        "Unexpected " + name + " vector length"
                    );
            }

            busy = true;
            for (const [name, offset, count] of specs) {
                send(
                    {name, count, points: n},
                    p.add(offset).readPointer().readByteArray(count * 4)
                );
            }
            done = true;
        } catch (e) {
            send({error: String(e)});
        } finally {
            busy = false;
        }
    }
});

send({ready: true, pid: Process.id});
""".replace("__TARGET_POINTS__", str(TARGET_POINTS))

script = session.create_script(js)
arrays = {}


def receive(message, data):
    if message["type"] != "send":
        print(message, flush=True)
        return

    meta = message["payload"]
    if data is None:
        print(json.dumps(meta), flush=True)
        return

    arrays[meta["name"]] = np.frombuffer(
        data, dtype="<f4"
    ).copy()
    print("Captured " + meta["name"], flush=True)

    if len(arrays) != 6:
        return

    n = TARGET_POINTS
    np.savez(OUT / f"{OUTPUT_NAME}_arrays.npz", **arrays)

    # Native rotations are xyzw; standard 3DGS PLY uses wxyz.
    rot = arrays["rotations"].reshape(n, 4)[:, [3, 0, 1, 2]]

    # Native SH: point, coefficient, RGB.
    # PLY SH: point, RGB, coefficient.
    sh = (
        arrays["sh"]
        .reshape(n, 15, 3)
        .transpose(0, 2, 1)
        .reshape(n, 45)
    )

    a = np.column_stack(
        (
            arrays["positions"].reshape(n, 3),
            np.zeros((n, 3), dtype=np.float32),
            arrays["colors"].reshape(n, 3),
            sh,
            arrays["alphas"],
            arrays["scales"].reshape(n, 3),
            rot,
        )
    ).astype("<f4")

    names = (
        ["x", "y", "z", "nx", "ny", "nz"]
        + [f"f_dc_{i}" for i in range(3)]
        + [f"f_rest_{i}" for i in range(45)]
        + ["opacity"]
        + [f"scale_{i}" for i in range(3)]
        + [f"rot_{i}" for i in range(4)]
    )

    header = (
        "ply\n"
        "format binary_little_endian 1.0\n"
        f"element vertex {n}\n"
        + "".join(f"property float {name}\n" for name in names)
        + "end_header\n"
    )
    path = OUT / f"{OUTPUT_NAME}.ply"
    with path.open("wb") as f:
        f.write(header.encode("ascii"))
        f.write(a.tobytes())

    print("SAVED " + str(path), flush=True)


script.on("message", receive)

try:
    script.load()
    input(
        "Waiting for the target scan to reload. "
        "Press Enter after SAVED appears.\n"
    )
finally:
    session.detach()
