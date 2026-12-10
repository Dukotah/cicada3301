"""G-02, run here: does OutGuess report a payload on an image that was never given one?

Upstream's own corpus/G-forensics/REPORT-G.md already closed G-02 (three blank controls through the
400-DPI Ghostscript pipeline, all three "extract" successfully with the same header).  The external
reading that put it back in the queue predates that closure.  What is worth doing here is the independent
reproduction, because it costs minutes now that OutGuess 0.2 builds: an image with *nothing* embedded,
made outside the book's pipeline altogether, is a stronger control than one made inside it.

Design:

  A. a blank white 2400x3600 JPEG at q95 (the book's page dimensions), a grayscale version, and a
     "text-like" version with shapes drawn on it -- nothing embedded in any of them;
  B. for each, `outguess -r` with the default key, and with three passphrases that upstream's own census
     names as never tried (`33011033`, `firfumferenfe`, `pilgrim`);
  C. the positive control the whole conclusion rests on: embed a known payload into one image with a
     known key and get it back, so "extraction fails" on the blanks is a fact about the images and not
     about a broken build.

Run under WSL, where OutGuess 0.2 is built: `wsl -e bash -lc 'python3 /mnt/c/.../lane_g02_outguess_control.py'`
"""
import hashlib
import os
import subprocess
import sys

from PIL import Image, ImageDraw

OG = "/tmp/og/outguess/outguess"
WORK = "/tmp/g02"
W, H = 2400, 3600


def make_images():
    os.makedirs(WORK, exist_ok=True)
    paths = {}
    p = os.path.join(WORK, "blank_rgb.jpg")
    Image.new("RGB", (W, H), (255, 255, 255)).save(p, quality=95)
    paths["blank_rgb"] = p
    p = os.path.join(WORK, "blank_gray.jpg")
    Image.new("L", (W, H), 255).save(p, quality=95)
    paths["blank_gray"] = p
    p = os.path.join(WORK, "textlike.jpg")
    im = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(im)
    for row in range(60):
        y = 120 + row * 55
        for col in range(12):
            x = 150 + col * 180
            d.line([(x, y), (x + 120, y)], fill=(0, 0, 0), width=3)
    im.save(p, quality=95)
    paths["textlike"] = p
    return paths


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def extract(img, tag, key=None):
    out = os.path.join(WORK, f"out_{tag}.bin")
    cmd = [OG, "-r"]
    if key is not None:
        cmd += ["-k", key]
    cmd += [img, out]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    size = os.path.getsize(out) if os.path.exists(out) else 0
    msg = " | ".join((r.stdout + r.stderr).strip().splitlines()[:3])
    return size, (sha(out) if size else ""), r.returncode, msg


def main():
    if not os.path.exists(OG):
        print(f"outguess not found at {OG}")
        return 2
    paths = make_images()
    print("images (nothing embedded in any of them):")
    for k, v in paths.items():
        print(f"  {k:11s} {os.path.getsize(v):>9d} B  sha {sha(v)}")

    print("\nA. extraction with the default key")
    rows = []
    for k, v in paths.items():
        size, digest, rc, msg = extract(v, k)
        rows.append((k, size, digest))
        print(f"  {k:11s} rc={rc}  out {size:>7d} B  sha {digest}   {msg}")

    print("\nB. the three passphrases upstream's census names as never tried")
    for key in ("33011033", "firfumferenfe", "pilgrim"):
        line = []
        for k, v in paths.items():
            size, digest, rc, msg = extract(v, f"{k}_{key}", key=key)
            line.append(f"{k}:{size}")
        print(f"  -k {key:14s} " + "  ".join(line))

    print("\nC. positive control: embed a known payload, then get it back")
    src = os.path.join(WORK, "payload.bin")
    with open(src, "wb") as f:
        f.write(b"CICADA3301 G-02 control payload " * 40)
    stego = os.path.join(WORK, "carrier_out.jpg")
    r = subprocess.run([OG, "-k", "controlkey", "-d", src, paths["textlike"], stego],
                       capture_output=True, text=True, timeout=300)
    print(f"  embed rc={r.returncode}: {' '.join((r.stdout + r.stderr).split())[:120]}")
    if os.path.exists(stego):
        size, digest, rc, msg = extract(stego, "carrier", key="controlkey")
        ok = False
        if size == os.path.getsize(src):
            ok = open(src, "rb").read() == open(os.path.join(WORK, "out_carrier.bin"), "rb").read()
        print(f"  extract rc={rc} out {size} B (payload {os.path.getsize(src)} B) -> "
              f"{'IDENTICAL, tool works' if ok else 'differs'}")
        size2, digest2, rc2, msg2 = extract(stego, "carrier_wrongkey", key="wrongkey")
        print(f"  wrong key on the same carrier: out {size2} B  {msg2}")

    print("\nreading rule fixed before the run: if the blanks yield a bulk extraction while nothing was")
    print("embedded, then a bulk extraction is not evidence of a payload, and the LP2 'extractions'")
    print("inherit that; the positive control shows the tool does return real payloads when there are any.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
