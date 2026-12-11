#!/usr/bin/env python3
"""lane 77 (G-01) -- marker-level provenance of the original 2014 onion page files.

The canonical Liber Primus artifacts are `2014onion7/0.jpg .. 57.jpg`, served by
a hand-written index.html from ky2khlqdf7qdznac.onion.  G-01 asks whether
anything downstream of those JPEGs (a PDF, a text layer, a font name) exists,
and what pipeline produced them.  This lane answers exactly the part that the
bytes can answer:

  * container and encoder settings (JFIF/Exif/Adobe/ICC/COM, DQT, sampling),
  * whether the encoder left a self-identifying string,
  * which ICC profile it embedded, down to its header and 'desc' tag,
  * whether all pages are one batch (identical tables / identical profile),
  * whether the quantisation tables match a scaled IJG Annex-K table, and at
    which quality -- that is the parameter that separates libjpeg clients.

Reading rule: an exact match to a scaled Annex-K table means "libjpeg or a
client of it" (cjpeg, PIL, ImageMagick, Ghostscript) and no more; the ICC
profile identity is the sharper fingerprint, because a renderer embeds its own
working-space profile.

Usage:
    python3 lane_jpeg_provenance.py page0.jpg page1.jpg ...
"""
from __future__ import annotations

import hashlib
import os
import struct
import sys

MARKER_NAMES = {
    0xD8: "SOI", 0xD9: "EOI", 0xDA: "SOS", 0xDB: "DQT", 0xC4: "DHT",
    0xDD: "DRI", 0xFE: "COM", 0xE0: "APP0", 0xE1: "APP1", 0xE2: "APP2",
    0xED: "APP13", 0xEE: "APP14", 0xEF: "APP15",
}
for _i in range(16):
    MARKER_NAMES.setdefault(0xC0 + _i, "SOF%d" % _i)

# IJG Annex K tables, natural order.
ANNEX_K = [
    16, 11, 10, 16, 24, 40, 51, 61,
    12, 12, 14, 19, 26, 58, 60, 55,
    14, 13, 16, 24, 40, 57, 69, 56,
    14, 17, 22, 29, 51, 87, 80, 62,
    18, 22, 37, 56, 68, 109, 103, 77,
    24, 35, 55, 64, 81, 104, 113, 92,
    49, 64, 78, 87, 103, 121, 120, 101,
    72, 92, 95, 98, 112, 100, 103, 99,
]
ANNEX_K_CHROMA = [
    17, 18, 24, 47, 99, 99, 99, 99,
    18, 21, 26, 66, 99, 99, 99, 99,
    24, 26, 56, 99, 99, 99, 99, 99,
    47, 66, 99, 99, 99, 99, 99, 99,
] + [99] * 32

# DQT stores coefficients in zigzag order.
ZIGZAG = [
    0, 1, 8, 16, 9, 2, 3, 10,
    17, 24, 32, 25, 18, 11, 4, 5,
    12, 19, 26, 33, 40, 48, 41, 34,
    27, 20, 13, 6, 7, 14, 21, 28,
    35, 42, 49, 56, 57, 50, 43, 36,
    29, 22, 15, 23, 30, 37, 44, 51,
    58, 59, 52, 45, 38, 31, 39, 46,
    53, 60, 61, 54, 47, 55, 62, 63,
]


def to_zigzag(natural):
    return [natural[i] for i in ZIGZAG]


def scale_table(base, quality):
    """libjpeg's jpeg_quality_scaling + scaling, in the order of `base`."""
    if quality <= 0:
        quality = 1
    if quality < 50:
        quality = 5000 // quality
    else:
        quality = 200 - quality * 2
    out = []
    for v in base:
        t = (v * quality + 50) // 100
        out.append(max(1, min(255, t)))
    return out


def best_quality_match(table):
    """Smallest-L1 match of a zigzag-ordered DQT table against scaled Annex K."""
    best = (None, None, 10 ** 9)
    for name, base in (("lum", to_zigzag(ANNEX_K)), ("chroma", to_zigzag(ANNEX_K_CHROMA))):
        for q in range(1, 101):
            cand = scale_table(base, q)
            err = sum(abs(a - b) for a, b in zip(table, cand))
            if err < best[2]:
                best = (name, q, err)
    return best


def parse_icc(profile):
    """Header and 'desc'/'dmnd' tags of an ICC profile."""
    out = {"size": None}
    if len(profile) < 132 or profile[36:40] != b"acsp":
        out["error"] = "not an ICC profile (no 'acsp' at 36)"
        return out
    out["size"] = struct.unpack(">I", profile[0:4])[0]
    out["cmm"] = profile[4:8].decode("latin-1")
    out["version"] = "%d.%d.%d" % (profile[8], profile[9] >> 4, profile[9] & 0xF)
    out["class"] = profile[12:16].decode("latin-1")
    out["space"] = profile[16:20].decode("latin-1")
    out["pcs"] = profile[20:24].decode("latin-1")
    y, mo, d, h, mi, sec = struct.unpack(">6H", profile[24:36])
    out["created"] = "%04d-%02d-%02d %02d:%02d:%02d" % (y, mo, d, h, mi, sec)
    out["platform"] = profile[40:44].decode("latin-1")
    out["creator"] = profile[80:84].decode("latin-1")
    try:
        ntags = struct.unpack(">I", profile[128:132])[0]
        tags = {}
        for i in range(min(ntags, 64)):
            base = 132 + 12 * i
            sig = profile[base:base + 4].decode("latin-1")
            off, ln = struct.unpack(">II", profile[base + 4:base + 12])
            body = profile[off:off + ln]
            if sig in ("desc", "dmnd") and len(body) > 12:
                asc = struct.unpack(">I", body[8:12])[0]
                txt = body[12:12 + max(0, asc - 1)]
                tags[sig] = txt.decode("latin-1", "replace")
            tags.setdefault(sig, "%d bytes" % ln)
        out["tags"] = tags
    except Exception as e:  # noqa: BLE001
        out["tag_error"] = str(e)
    return out


def parse(path):
    data = open(path, "rb").read()
    info = {"path": path, "size": len(data), "sha": hashlib.sha256(data).hexdigest()[:16],
            "markers": [], "app": {}, "com": [], "dqt": [], "sof": None, "dri": None,
            "scans": 0, "adobe": None, "icc_chunks": []}
    i = 2
    while i < len(data) - 1:
        if data[i] != 0xFF:
            i += 1
            continue
        m = data[i + 1]
        if m in (0xD8, 0xD9) or 0xD0 <= m <= 0xD7 or m == 0x01:
            info["markers"].append(MARKER_NAMES.get(m, "%02X" % m))
            i += 2
            continue
        if m == 0x00:
            i += 1
            continue
        ln = struct.unpack(">H", data[i + 2:i + 4])[0]
        payload = data[i + 4:i + 2 + ln]
        name = MARKER_NAMES.get(m, "M%02X" % m)
        info["markers"].append("%s(%d)" % (name, ln))
        if m in (0xE0, 0xE1, 0xE2, 0xEE, 0xFE):
            head = payload[:64]
            txt = "".join(chr(c) if 32 <= c < 127 else "." for c in head)
            if m == 0xFE:
                info["com"].append(payload.decode("latin-1", "replace").strip())
            else:
                info["app"].setdefault(name, []).append(txt)
        if m == 0xE2 and payload[:11] == b"ICC_PROFILE":
            info["icc_chunks"].append(payload[14:])
        if m == 0xEE:
            info["adobe"] = payload[:12].hex()
        if m == 0xDB:
            j = 0
            while j < len(payload):
                pq = payload[j] >> 4
                tq = payload[j] & 0x0F
                j += 1
                if pq:
                    tbl = list(struct.unpack(">64H", payload[j:j + 128]))
                    j += 128
                else:
                    tbl = list(payload[j:j + 64])
                    j += 64
                info["dqt"].append((tq, pq, tbl))
        if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
            prec, h, w, nc = struct.unpack(">BHHB", payload[:6])
            comps = []
            for c in range(nc):
                cid, hv, tq = payload[6 + 3 * c:9 + 3 * c]
                comps.append((cid, hv >> 4, hv & 0xF, tq))
            info["sof"] = {"marker": name, "precision": prec, "h": h, "w": w,
                           "ncomp": nc, "comps": comps}
        if m == 0xDD:
            info["dri"] = struct.unpack(">H", payload[:2])[0]
        if m == 0xDA:
            info["scans"] += 1
        i += 2 + ln
    return info


def report(p, d, verbose=True):
    if verbose:
        print("=" * 78)
        print("%s  %d bytes  sha %s" % (os.path.basename(p), d["size"], d["sha"]))
        s = d["sof"]
        if s:
            print("  frame  %s %dx%d  precision %d  comps %d  sampling %s" % (
                s["marker"], s["w"], s["h"], s["precision"], s["ncomp"],
                " ".join("%d:%dx%d(t%d)" % c for c in s["comps"])))
        print("  scans %d   DRI %s" % (d["scans"], d["dri"]))
        print("  markers: %s" % " ".join(d["markers"][:14]))
        for k, v in d["app"].items():
            print("  %s: %s" % (k, v[0] if len(v) == 1 else v))
        if d["adobe"]:
            print("  APP14 hex: %s" % d["adobe"])
        print("  COM: %s" % (repr(d["com"]) if d["com"] else "(none -- encoder did not self-identify)"))
        if d["icc_chunks"]:
            prof = b"".join(d["icc_chunks"])
            rep = parse_icc(prof)
            print("  ICC: %d bytes, sha %s" % (len(prof), hashlib.sha256(prof).hexdigest()[:16]))
            for k in ("cmm", "version", "class", "space", "pcs", "created", "platform", "creator"):
                if k in rep:
                    print("       %-9s %r" % (k, rep[k]))
            for sig in ("desc", "dmnd"):
                if sig in rep.get("tags", {}):
                    print("       %-9s %r" % (sig, rep["tags"][sig]))
        for tq, pq, tbl in d["dqt"]:
            kind, q, err = best_quality_match(tbl)
            print("  DQT t%d prec %d (zigzag): best IJG %s @q=%s, L1 err %d%s" % (
                tq, pq, kind, q, err, "" if err == 0 else "   NOT standard"))
            print("       first 16: %s" % " ".join("%d" % v for v in tbl[:16]))
    return d


def main(argv):
    paths = argv[1:]
    if not paths:
        print(__doc__)
        return 2
    parsed = []
    for p in paths:
        try:
            parsed.append((p, parse(p)))
        except Exception as e:  # noqa: BLE001
            print("%s: parse failed: %s" % (p, e))
    quiet = len(parsed) > 8
    for p, d in parsed:
        report(p, d, verbose=not quiet)
        if quiet:
            s = d["sof"] or {}
            q = best_quality_match(d["dqt"][0][2])[1] if d["dqt"] else None
            prof = b"".join(d["icc_chunks"])
            print("%-8s %dx%d c=%d q=%s icc=%s com=%s" % (
                os.path.basename(p), s.get("w", 0), s.get("h", 0), s.get("ncomp", 0), q,
                hashlib.sha256(prof).hexdigest()[:8] if prof else "-",
                bool(d["com"])))
    if len(parsed) > 1:
        sigs = {}
        for p, d in parsed:
            prof = b"".join(d["icc_chunks"])
            key = (d["sof"]["w"] if d["sof"] else None,
                   d["sof"]["h"] if d["sof"] else None,
                   d["sof"]["ncomp"] if d["sof"] else None,
                   tuple(tuple(t) for _, _, t in d["dqt"]),
                   hashlib.sha256(prof).hexdigest()[:16] if prof else None)
            sigs.setdefault(key, []).append(os.path.basename(p))
        print("=" * 78)
        print("batch check: %d files -> %d distinct (frame, DQT values, ICC) signatures"
              % (len(parsed), len(sigs)))
        for key, names in sigs.items():
            print("  %dx%d c=%d icc=%s : %d files %s" % (
                key[0], key[1], key[2], key[4], len(names),
                names[:4] + (["..."] if len(names) > 4 else [])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
