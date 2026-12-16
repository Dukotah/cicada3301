"""SHA-256 verified downloader for C23 OpenMP+GPT-2 public-domain Gutenberg language model bundle.

Downloads compressed model assets from GitHub Release tag `c23-models-v1` on
`y22t19053/cicada3301`, verifies both compressed and uncompressed SHA-256 digests,
and decompresses in place using Python standard library only.
"""
import argparse
import gzip
import hashlib
import os
import shutil
import ssl
import subprocess
import urllib.request

WORK = os.path.dirname(os.path.abspath(__file__))
RELEASE_BASE = os.environ.get(
    "C23_MODEL_RELEASE_BASE",
    "https://github.com/y22t19053/cicada3301/releases/download/c23-models-v1",
)

ASSETS = [
    {
        "filename": "c23_lexicon_homographs.json",
        "raw_bytes": 20608328,
        "raw_sha256": "245537038b4efb0d6c922413c98fa9909d339b70449324a2e92e1815f9125460",
        "gz_filename": "c23_lexicon_homographs.json.gz",
        "gz_bytes": 5907304,
        "gz_sha256": "6849abd09df3c12125360efbf2eeead7d0c109eeb4f0443bd1f3c1a54f8ad637",
    },
    {
        "filename": "c23_models_en_v5.bin",
        "raw_bytes": 852189979,
        "raw_sha256": "7f32f31c97666277bb11d87fcb4b871c43b73f5760efc10d26ab417e312275e9",
        "gz_filename": "c23_models_en_v5.bin.gz",
        "gz_bytes": 470294707,
        "gz_sha256": "740af05bf27861b4e10ef2e7688b82c5c3d6c60585aeff6e1f38dc9ac01b2f7f",
    },
]


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1 << 22)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _download_url(url: str, dst_path: str) -> None:
    try:
        ctx = None
        try:
            import certifi
            ctx = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            ctx = ssl.create_default_context()
        req = urllib.request.Request(url, headers={"User-Agent": "cicada3301-c23-model-fetcher/1.0"})
        with urllib.request.urlopen(req, timeout=300, context=ctx) as resp, open(dst_path, "wb") as fout:
            shutil.copyfileobj(resp, fout, length=1 << 20)
        return
    except Exception:
        curl_bin = shutil.which("curl.exe" if os.name == "nt" else "curl") or shutil.which("curl")
        if curl_bin:
            subprocess.run([curl_bin, "-fSL", "--retry", "3", "-o", dst_path, url], check=True)
            return
        raise


def ensure_models(dest_dir: str = WORK) -> None:
    os.makedirs(dest_dir, exist_ok=True)
    for item in ASSETS:
        out_path = os.path.join(dest_dir, item["filename"])
        if os.path.exists(out_path) and os.path.getsize(out_path) == item["raw_bytes"]:
            if sha256_file(out_path) == item["raw_sha256"]:
                print(f"[c23-models] Verified existing {item['filename']} (SHA-256 OK)", flush=True)
                continue

        url = f"{RELEASE_BASE}/{item['gz_filename']}"
        gz_tmp = out_path + ".gz.part"
        raw_tmp = out_path + ".part"
        print(f"[c23-models] Downloading {url} ({item['gz_bytes'] / (1024 * 1024):.1f} MB)...", flush=True)
        _download_url(url, gz_tmp)

        gz_sha = sha256_file(gz_tmp)
        if gz_sha != item["gz_sha256"]:
            os.remove(gz_tmp)
            raise RuntimeError(f"Compressed SHA-256 mismatch for {item['gz_filename']}: {gz_sha}")

        print(f"[c23-models] Decompressing {item['filename']}...", flush=True)
        with gzip.open(gz_tmp, "rb") as fin, open(raw_tmp, "wb") as fout:
            shutil.copyfileobj(fin, fout, length=1 << 22)
        os.remove(gz_tmp)

        raw_sha = sha256_file(raw_tmp)
        if raw_sha != item["raw_sha256"]:
            os.remove(raw_tmp)
            raise RuntimeError(f"Decompressed SHA-256 mismatch for {item['filename']}: {raw_sha}")

        os.replace(raw_tmp, out_path)
        print(f"[c23-models] Ready: {out_path} ({item['raw_bytes']:,} bytes, SHA-256 OK)", flush=True)


def main():
    ap = argparse.ArgumentParser(description="Download and SHA-256 verify C23 OpenMP+GPT-2 model assets")
    ap.add_argument("--dest", default=WORK, help="Destination directory for decompressed model files")
    a = ap.parse_args()
    ensure_models(a.dest)


if __name__ == "__main__":
    main()
