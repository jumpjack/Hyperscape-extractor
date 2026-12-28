import datetime
import gzip
import hashlib
import json
import struct
from pathlib import Path

import frida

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
script = session.create_script(r"""
const mod = Process.getModuleByName("libConstellusUnityPlugin.so");

Interceptor.attach(mod.getExportByName("SetModelDataBuffer"), {
    onEnter(args) {
        try {
            const size = args[2].toUInt32();
            if (size < 16 || size > 256 * 1024 * 1024)
                return;

            const name = args[0].readUtf8String();
            const data = args[1].readByteArray(size);

            send({name, size}, data);
        } catch (e) {
            send({error: String(e)});
        }
    }
});

send({ready: true, pid: Process.id});
""")

seen = set()


def receive(message, data):
    if message["type"] != "send":
        print(json.dumps(message), flush=True)
        return

    meta = message["payload"]
    if data is None:
        print(json.dumps(meta, ensure_ascii=False), flush=True)
        return

    digest = hashlib.sha256(data).hexdigest()
    if digest in seen:
        print(
            json.dumps({
                "duplicate": meta.get("name"),
                "sha256": digest,
            }),
            flush=True,
        )
        return
    seen.add(digest)

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    model_id = Path(meta["name"]).stem
    if not model_id.isdecimal():
        model_id = "model"

    payload = data
    if data[:2] == b"\x1f\x8b":
        try:
            payload = gzip.decompress(data)
            meta["decompressed_size"] = len(payload)
        except Exception as exc:
            meta["gzip_error"] = str(exc)

    suffix = ".bin"
    if payload[:4] == b"NGSP":
        suffix = ".spz"
        meta["spz_magic_verified"] = True

        if len(payload) >= 16:
            magic, version, n, degree, frac, flags, reserved = (
                struct.unpack_from("<4sIIBBBB", payload)
            )
            meta.update({
                "version": version,
                "points": n,
                "sh_degree": degree,
                "fractional_bits": frac,
                "flags": flags,
            })

    path = OUT / f"{stamp}_{model_id}{suffix}"

    # Save the original buffer, including its gzip wrapper.
    path.write_bytes(data)
    meta.update({
        "path": str(path),
        "sha256": digest,
        "header": data[:32].hex(),
        "decompressed_header": payload[:32].hex(),
    })

    path.with_suffix(".json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(meta, ensure_ascii=False), flush=True)


script.on("message", receive)

try:
    script.load()
    input(
        "Capture active. Switch away and reload your scan. "
        "Press Enter to detach.\n"
    )
finally:
    session.detach()
