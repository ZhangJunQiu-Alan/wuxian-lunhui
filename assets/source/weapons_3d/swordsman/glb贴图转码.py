"""把 GLB 里 Blender 写的 JPEG 贴图用 PIL 重新编码。

Blender 5.3（OIIO）写出的 JPEG，Godot 4.7 的 libjpeg-turbo 解不开（导入时报
"Couldn't load image index 0 with its given mimetype: image/jpeg"，模型没有贴图）。
用 PIL 重新编码一遍就能正常导入。精修库.export_glb 导出后会自动调用这个脚本。

用法：python3 glb贴图转码.py a.glb [b.glb ...]
"""
import io
import json
import struct
import sys

from PIL import Image


def _pad(b, fill=b"\0"):
    return b + fill * (-len(b) % 4)


def recode(path, quality=90):
    data = open(path, "rb").read()
    magic, version, _ = struct.unpack("<4sII", data[:12])
    assert magic == b"glTF" and version == 2, path
    jlen, jtype = struct.unpack("<I4s", data[12:20])
    assert jtype == b"JSON"
    doc = json.loads(data[20:20 + jlen])
    pos = 20 + jlen
    blen, btype = struct.unpack("<I4s", data[pos:pos + 8])
    assert btype == b"BIN\0"
    bin_ = data[pos + 8:pos + 8 + blen]

    views = doc["bufferViews"]
    chunks = [bin_[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]] for v in views]
    n = 0
    for im in doc.get("images", []):
        if im.get("mimeType") != "image/jpeg":
            continue
        i = im["bufferView"]
        pic = Image.open(io.BytesIO(chunks[i])).convert("RGB")
        out = io.BytesIO()
        pic.save(out, "JPEG", quality=quality, optimize=True)
        chunks[i] = out.getvalue()
        n += 1
    if not n:
        return 0
    new_bin = b""
    for v, c in zip(views, chunks):
        v["byteOffset"] = len(new_bin)
        v["byteLength"] = len(c)
        new_bin = _pad(new_bin + c)
    doc["buffers"][0]["byteLength"] = len(new_bin)
    js = _pad(json.dumps(doc, separators=(",", ":")).encode(), b" ")
    body = struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(new_bin), b"BIN\0") + new_bin
    open(path, "wb").write(struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body)
    return n


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(p, "recoded", recode(p), "jpeg")
