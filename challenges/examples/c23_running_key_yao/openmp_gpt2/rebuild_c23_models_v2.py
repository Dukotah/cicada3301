"""Auditable manifest verifier & clean-room rebuild script for `c23-models-v3`.

Author: Jason Yao (@y22t19053) <jason.yao@users.noreply.github.com>

Usage:
  # Verify both Gutenberg ID manifests and print sorted PG ID lists:
  python openmp_gpt2/rebuild_c23_models_v2.py --verify-manifests

  # Rebuild all four v3 model files from Project Gutenberg (excludes PG #828 by default):
  python openmp_gpt2/rebuild_c23_models_v2.py --out-dir ./rebuilt_v3
"""
import argparse
import csv
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

WORK = os.path.dirname(os.path.abspath(__file__))
EX_ROOT = os.path.dirname(WORK)
REPO_ROOT = os.path.abspath(os.path.join(EX_ROOT, "..", ".."))
EN_TSV = os.path.join(WORK, "gutenberg_english_151.tsv")
LA_TSV = os.path.join(WORK, "gutenberg_latin_75.tsv")

EN_KILL_WORDS = {
    "the", "with", "that", "this", "from", "which", "have", "were", "their",
    "would", "there", "gutenberg", "ebook", "copyright", "project",
    "transcriber", "edition", "english", "chapter", "translated", "published",
    "university", "london", "oxford", "cambridge", "printed",
}


def _load_tsv(path: str) -> list[dict[str, str]]:
    with open(path, "r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def verify_manifests(quiet: bool = False) -> tuple[list[int], list[int]]:
    en_rows = _load_tsv(EN_TSV)
    la_rows = _load_tsv(LA_TSV)
    assert len(en_rows) == 151, f"Expected 151 English rows, got {len(en_rows)}"
    assert len(la_rows) == 75, f"Expected 75 Latin rows, got {len(la_rows)}"

    en_words = sum(int(r["cleaned_words"]) for r in en_rows)
    la_words = sum(int(r["cleaned_words"]) for r in la_rows)
    assert en_words == 16160799, f"English cleaned words {en_words} != 16160799"
    assert la_words == 3708694, f"Latin cleaned words {la_words} != 3708694"

    en_pg_rows = [r for r in en_rows if r["gutenberg_id"] != "N/A"]
    en_repo_rows = [r for r in en_rows if r["origin"] == "repo_armada18"]
    en_wfst_only = [r for r in en_rows if r["models_used_in"] == "wfst_only"]
    assert len(en_pg_rows) == 148, f"Expected 148 PG English rows, got {len(en_pg_rows)}"
    assert len(en_repo_rows) == 3, f"Expected 3 repo_armada18 rows, got {len(en_repo_rows)}"
    assert [r["gutenberg_id"] for r in en_wfst_only] == ["1"], f"Unexpected wfst_only rows: {en_wfst_only}"

    en_distinct = sorted({int(r["gutenberg_id"]) for r in en_pg_rows})
    la_distinct = sorted({int(r["gutenberg_id"]) for r in la_rows})
    assert len(en_distinct) == 141, f"Expected 141 distinct English PG IDs, got {len(en_distinct)}"
    assert len(la_distinct) == 75, f"Expected 75 distinct Latin PG IDs, got {len(la_distinct)}"

    pg828 = [r for r in la_rows if r["gutenberg_id"] == "828"]
    assert len(pg828) == 1 and pg828[0]["audit_note"] == "VOID_overlap_sealed_tierD_v1", "PG #828 audit note missing"

    if not quiet:
        print(f"[manifest-ok] English: {len(en_rows)} rows ({len(en_pg_rows)} PG / {len(en_distinct)} distinct IDs + {len(en_repo_rows)} repo_armada18), {en_words:,} cleaned words")
        print(f"[manifest-ok] Latin:   {len(la_rows)} rows ({len(la_distinct)} distinct PG IDs, PG #828 flagged {pg828[0]['audit_note']}), {la_words:,} cleaned words")
        print("English PG IDs (141 distinct):", ",".join(str(x) for x in en_distinct))
        print("Latin PG IDs (75 distinct):", ",".join(str(x) for x in la_distinct))
    return en_distinct, la_distinct


def _strip_gutenberg(raw: str) -> str:
    for sm in ("*** START OF THE PROJECT GUTENBERG", "*** START OF THIS PROJECT GUTENBERG", "***START OF THE PROJECT GUTENBERG"):
        s = raw.find(sm)
        if s >= 0:
            nl = raw.find("\n", s)
            if nl >= 0:
                raw = raw[nl + 1 :]
    for em in ("*** END OF THE PROJECT GUTENBERG", "*** END OF THIS PROJECT GUTENBERG", "***END OF THE PROJECT GUTENBERG", "End of the Project Gutenberg EBook", "End of Project Gutenberg's"):
        e = raw.find(em)
        if e >= 0:
            raw = raw[:e]
    return raw


def _fetch_gutenberg_text(gid: int, cache_dir: str) -> str:
    os.makedirs(cache_dir, exist_ok=True)
    cached = os.path.join(cache_dir, f"pg{gid}.txt")
    if os.path.isfile(cached) and os.path.getsize(cached) > 256:
        return open(cached, "rb").read().decode("utf-8", errors="replace")
    urls = [
        f"https://www.gutenberg.org/cache/epub/{gid}/pg{gid}.txt",
        f"https://www.gutenberg.org/files/{gid}/{gid}-0.txt",
        f"https://www.gutenberg.org/files/{gid}/{gid}.txt",
    ]
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "cicada3301-c23-rebuilder/1.0"})
            data = urllib.request.urlopen(req, timeout=30).read()
            if len(data) > 256 and b"<html" not in data[:512].lower():
                open(cached, "wb").write(data)
                return data.decode("utf-8", errors="replace")
        except Exception:
            continue
    raise RuntimeError(f"Failed to download Project Gutenberg text #{gid}")


def _build_forbidden_15shingles(C23, H) -> set[tuple[str, ...]]:
    forb: set[tuple[str, ...]] = set()
    def _add(raw: str) -> None:
        ws = [w.replace("'", "") for s in C23.sentences(raw) for w in s]
        for i in range(max(0, len(ws) - 14)):
            forb.add(tuple(ws[i : i + 15]))
    for rel in list(H.DEV_ENGLISH) + [C23.DEV_LATIN, C23.DEV_KJV]:
        fp = H.repo_path(rel)
        if os.path.isfile(fp):
            txt = open(fp, "rb").read().decode("utf-8", errors="replace")
            _add(txt)
            _add(_strip_gutenberg(txt))
    for lp_rel in (
        "data/keys/armada18/lp1_english_forward.txt",
        "data/keys/armada18/lp1_english_reversed.txt",
        "data/keys/armada18/cicada_koans_and_lp_sections.txt",
        "data/keys/armada18/cicada_2012_2013_puzzle_texts.txt",
        "data/keys/armada18/cicada_pgp_messages.txt",
    ):
        fp = H.repo_path(lp_rel)
        if os.path.isfile(fp):
            _add(open(fp, "rb").read().decode("utf-8", errors="replace"))
    sp_json = os.path.join(REPO_ROOT, "liber-primus", "SOLVED-PAGES.json")
    if os.path.isfile(sp_json):
        _add(open(sp_json, "rb").read().decode("utf-8", errors="replace"))
    return forb


def _scrub_sentences(raw_text: str, forb: set[tuple[str, ...]], C23, latin_only: bool = False) -> str:
    sents = C23.sentences(_strip_gutenberg(raw_text))
    if latin_only and sents:
        sents = [s for s in sents if len(s) >= 3 and not any(w in EN_KILL_WORDS for w in s)]
    for _ in range(6):
        flat_w, w_to_s = [], []
        for si, s in enumerate(sents):
            for w in s:
                flat_w.append(w.replace("'", ""))
                w_to_s.append(si)
        bad = set()
        for i in range(max(0, len(flat_w) - 14)):
            if tuple(flat_w[i : i + 15]) in forb:
                bad.update(w_to_s[i : i + 15])
        if not bad:
            break
        sents = [s for si, s in enumerate(sents) if si not in bad]
    return "\n".join(" ".join(s) + "." for s in sents) + "\n" if sents else ""


def _compile_build_lm(build_lm_cpp: str, build_lm_bin: str, out_dir: str) -> None:
    for cxx in ("g++", "clang++"):
        if shutil.which(cxx):
            subprocess.run([cxx, "-O3", "-std=c++17", "-march=native", build_lm_cpp, "-o", build_lm_bin], check=True)
            return
    if os.name == "nt":
        flags = ["/nologo", "/utf-8", "/O2", "/arch:AVX2", "/std:c++17", "/EHsc"]
        cl_bin = shutil.which("cl")
        if cl_bin:
            subprocess.run([cl_bin, *flags, build_lm_cpp, f"/Fe:{build_lm_bin}"], cwd=out_dir, check=True)
            return
        pf86 = os.environ.get("ProgramFiles(x86)", "")
        vc_bats = sorted(glob.glob(os.path.join(pf86, "Microsoft Visual Studio", "*", "*", "VC", "Auxiliary", "Build", "vcvars64.bat"))) if pf86 else []
        if vc_bats:
            flag_str = " ".join(flags)
            with tempfile.NamedTemporaryFile("w", suffix=".bat", delete=False, encoding="utf-8") as bf:
                bf.write(f'@echo off\ncall "{vc_bats[-1]}" >nul\nif errorlevel 1 exit /b 1\ncl {flag_str} "{build_lm_cpp}" /Fe:"{build_lm_bin}"\n')
                bat_path = bf.name
            try:
                subprocess.run([bat_path], cwd=out_dir, check=True)
            finally:
                if os.path.exists(bat_path):
                    os.remove(bat_path)
                obj_p = os.path.join(out_dir, "build_lm.obj")
                if os.path.exists(obj_p):
                    os.remove(obj_p)
            return
    raise RuntimeError("No C++17 compiler (g++, clang++, or cl) found to build build_lm.cpp")


def rebuild_all(out_dir: str, exclude_ids: set[int], cache_dir: str) -> None:
    sys.path.insert(0, os.path.join(REPO_ROOT, "challenges"))
    import _heavy as H  # noqa: E402
    import c23_running_key as C23  # noqa: E402

    os.makedirs(out_dir, exist_ok=True)
    forb = _build_forbidden_15shingles(C23, H)
    en_rows, la_rows = _load_tsv(EN_TSV), _load_tsv(LA_TSV)

    en_all, en_openmp, la_all = [], [], []
    en_clean_dir = os.path.join(out_dir, "clean_en")
    la_clean_dir = os.path.join(out_dir, "clean_la")
    os.makedirs(en_clean_dir, exist_ok=True)
    os.makedirs(la_clean_dir, exist_ok=True)

    for row in en_rows:
        gid = row["gutenberg_id"]
        if gid != "N/A" and int(gid) in exclude_ids:
            continue
        if row["origin"] == "repo_armada18":
            bk = re.search(r"Book (\d)", row["title"]).group(1)
            raw = open(H.repo_path(f"data/keys/armada18/agrippa_occult_philosophy_book{bk}_1651jf.txt"), "rb").read().decode("utf-8", errors="replace")
        else:
            raw = _fetch_gutenberg_text(int(gid), cache_dir)
        out_p = os.path.join(en_clean_dir, f"{int(row['index']):03d}_pg{gid}.txt")
        open(out_p, "w", encoding="utf-8").write(_scrub_sentences(raw, forb, C23, latin_only=False))
        en_all.append(out_p)
        if row["models_used_in"] == "wfst+openmp":
            en_openmp.append(out_p)

    for row in la_rows:
        gid = int(row["gutenberg_id"])
        if gid in exclude_ids:
            continue
        raw = _fetch_gutenberg_text(gid, cache_dir)
        out_p = os.path.join(la_clean_dir, f"{int(row['index']):03d}_pg{gid}.txt")
        cleaned = _scrub_sentences(raw, forb, C23, latin_only=True)
        if cleaned:
            open(out_p, "w", encoding="utf-8").write(cleaned)
            la_all.append(out_p)

    en_wfst_list = os.path.join(out_dir, "wfst_en_list.txt")
    en_omp_list = os.path.join(out_dir, "openmp_en_list.txt")
    la_wfst_list = os.path.join(out_dir, "wfst_la_list.txt")
    open(en_wfst_list, "w", encoding="utf-8").write("\n".join(en_all) + "\n")
    open(en_omp_list, "w", encoding="utf-8").write("\n".join(en_openmp) + "\n")
    open(la_wfst_list, "w", encoding="utf-8").write("\n".join(la_all) + "\n")

    build_lm_cpp = os.path.join(EX_ROOT, "wfst_cpu", "build_lm.cpp")
    build_lm_bin = os.path.join(out_dir, "build_lm" + (".exe" if os.name == "nt" else ""))
    _compile_build_lm(build_lm_cpp, build_lm_bin, out_dir)
    subprocess.run([build_lm_bin, en_wfst_list, os.path.join(out_dir, "c23_wfst_en_clean_v2.bin")], cwd=REPO_ROOT, check=True)
    la_out_name = "c23_wfst_latin_clean_v3.bin" if 828 in exclude_ids else "c23_wfst_latin_clean_v2.bin"
    subprocess.run([build_lm_bin, la_wfst_list, os.path.join(out_dir, la_out_name)], cwd=REPO_ROOT, check=True)
    subprocess.run(
        [
            sys.executable,
            os.path.join(WORK, "build_openmp_models.py"),
            "--train-list",
            en_omp_list,
            "--out-bin",
            os.path.join(out_dir, "c23_models_en_clean_v2.bin"),
            "--out-homo",
            os.path.join(out_dir, "c23_lexicon_homographs_v2.json"),
        ],
        check=True,
    )
    print(f"[rebuild-ok] Rebuilt all 4 model artifacts in {out_dir}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Verify manifests or rebuild c23-models-v3 from Project Gutenberg")
    ap.add_argument("--verify-manifests", action="store_true")
    ap.add_argument("--out-dir", default="")
    ap.add_argument("--corpus-cache", default="")
    ap.add_argument("--exclude-gutenberg-ids", default="828", help="Comma-separated PG IDs to omit during rebuild (default: 828; pass none for all 75)")
    args = ap.parse_args()
    if args.verify_manifests or not args.out_dir:
        verify_manifests(quiet=False)
    if args.out_dir:
        raw_ex = args.exclude_gutenberg_ids.strip().lower()
        ex = set() if raw_ex in ("", "none") else {int(x.strip()) for x in raw_ex.split(",") if x.strip()}
        cache_dir = args.corpus_cache or os.path.join(args.out_dir, "pg_cache")
        rebuild_all(os.path.abspath(args.out_dir), ex, cache_dir)


if __name__ == "__main__":
    main()
