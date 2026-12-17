"""SHA-256 verified downloader for C23 Five-Tier Zero-Overlap Project Gutenberg Model Bundle (`c23-models-v2`).

Downloads compressed public-domain Project Gutenberg model assets from GitHub Release tag `c23-models-v2`
on `y22t19053/cicada3301`, verifies both compressed and uncompressed SHA-256 digests, and decompresses
in place using Python standard library only.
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
    "https://github.com/y22t19053/cicada3301/releases/download/c23-models-v2",
)

ASSETS = [
    {
        "filename": "c23_lexicon_homographs_v2.json",
        "profiles": [
            "all",
            "openmp"
        ],
        "raw_bytes": 20416778,
        "raw_sha256": "dc9d49ecd5a92a576f06300bc3f072cbe53b43e41669ea7eface7ba9220ae542",
        "gz_filename": "c23_lexicon_homographs_v2.json.gz",
        "gz_bytes": 4710363,
        "gz_sha256": "846c5b940355b6a6ebf7bbe2cea4216c55eb1ef6f6328c449d415c79d0f9ea2f"
    },
    {
        "filename": "c23_wfst_latin_clean_v2.bin",
        "profiles": [
            "all",
            "wfst"
        ],
        "raw_bytes": 153975768,
        "raw_sha256": "e9b669193952c2973b589a1ae178aafd6c2716350257609ac1b4e05616a2d80a",
        "gz_filename": "c23_wfst_latin_clean_v2.bin.gz",
        "gz_bytes": 74096234,
        "gz_sha256": "2d6145f79762ba125a9b11a3f29a461893bb3deacc9de94808eae2b396b1873a"
    },
    {
        "filename": "c23_wfst_en_clean_v2.bin",
        "profiles": [
            "all",
            "wfst"
        ],
        "raw_bytes": 308618800,
        "raw_sha256": "09ec01c650a28174bdcd2e2ab5e2340dfa3806bb7770115c12801c5dd5f7baa5",
        "gz_filename": "c23_wfst_en_clean_v2.bin.gz",
        "gz_bytes": 152410899,
        "gz_sha256": "6feaa5b925ce2eb6454b986fc50180d3719d0f627309a3bba450297dfac8e548"
    },
    {
        "filename": "c23_models_en_clean_v2.bin",
        "profiles": [
            "all",
            "openmp"
        ],
        "raw_bytes": 980722985,
        "raw_sha256": "ff946fa9e283f5a6725c1b95499e34e32dab41eaffa0e222cadfabed424fea64",
        "gz_filename": "c23_models_en_clean_v2.bin.gz",
        "gz_bytes": 501322064,
        "gz_sha256": "a52ebb72c1723f9e8114b1000fda8d2eec25fa3f69493789e6ea45c638944741"
    }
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
        req = urllib.request.Request(url, headers={"User-Agent": "cicada3301-c23-model-fetcher/2.0"})
        with urllib.request.urlopen(req, timeout=300, context=ctx) as resp, open(dst_path, "wb") as fout:
            shutil.copyfileobj(resp, fout, length=1 << 20)
        return
    except Exception:
        curl_bin = shutil.which("curl.exe" if os.name == "nt" else "curl") or shutil.which("curl")
        if curl_bin:
            subprocess.run([curl_bin, "-fSL", "--retry", "3", "-o", dst_path, url], check=True)
            return
        raise


def ensure_models(dest_dir: str = WORK, profile: str = "all") -> None:
    os.makedirs(dest_dir, exist_ok=True)
    for item in ASSETS:
        if profile not in item["profiles"]:
            continue
        out_path = os.path.join(dest_dir, item["filename"])
        if os.path.exists(out_path) and os.path.getsize(out_path) == item["raw_bytes"]:
            if sha256_file(out_path) == item["raw_sha256"]:
                print(f"[c23-models-v2] Verified existing {item['filename']} (SHA-256 OK)", flush=True)
                continue

        url = f"{RELEASE_BASE}/{item['gz_filename']}"
        gz_tmp = out_path + ".gz.part"
        raw_tmp = out_path + ".part"
        print(f"[c23-models-v2] Downloading {url} ({item['gz_bytes'] / (1024 * 1024):.1f} MB)...", flush=True)
        _download_url(url, gz_tmp)

        gz_sha = sha256_file(gz_tmp)
        if gz_sha != item["gz_sha256"]:
            os.remove(gz_tmp)
            raise RuntimeError(f"Compressed SHA-256 mismatch for {item['gz_filename']}: {gz_sha}")

        print(f"[c23-models-v2] Decompressing {item['filename']}...", flush=True)
        with gzip.open(gz_tmp, "rb") as fin, open(raw_tmp, "wb") as fout:
            shutil.copyfileobj(fin, fout, length=1 << 22)
        os.remove(gz_tmp)

        raw_sha = sha256_file(raw_tmp)
        if raw_sha != item["raw_sha256"]:
            os.remove(raw_tmp)
            raise RuntimeError(f"Decompressed SHA-256 mismatch for {item['filename']}: {raw_sha}")

        os.replace(raw_tmp, out_path)
        print(f"[c23-models-v2] Ready: {out_path} ({item['raw_bytes']:,} bytes, SHA-256 OK)", flush=True)


def main():
    ap = argparse.ArgumentParser(description="Download and SHA-256 verify C23 v2 zero-overlap model assets")
    ap.add_argument("--dest", default=WORK, help="Destination directory for decompressed model files")
    ap.add_argument("--profile", default="all", choices=["all", "wfst", "openmp"])
    a = ap.parse_args()
    ensure_models(a.dest, a.profile)


if __name__ == "__main__":
    main()
