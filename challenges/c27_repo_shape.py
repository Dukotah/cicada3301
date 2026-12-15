"""C27 checker: One door. Is the repo navigable without losing history? (CHALLENGES.md, C27)

    python3 challenges/c27_repo_shape.py                 # all gates, G0 runs the slow scripts (~1 min)
    python3 challenges/c27_repo_shape.py --gate G1       # one gate (repeatable: --gate G1 --gate G3)
    python3 challenges/c27_repo_shape.py --gate G0 --fast   # G0 without the three subprocess runs
    python3 challenges/c27_repo_shape.py --baseline      # the measured "first-pass scan" table, live
    python3 challenges/c27_repo_shape.py --self-test     # synthetic fixture: every gate passes clean, fails planted
    python3 challenges/c27_repo_shape.py --json          # machine-readable result (combine with any of the above)
    python3 challenges/c27_repo_shape.py --base <rev>    # G0 also checks no file tracked at <rev> was deleted
                                                          # without a MOVED.json entry

Exit code 0 only if every selected gate passes. Each gate is scored independently, so a PR can fix
one gate at a time. Nothing here writes to the repo.

=====================================================================================================
DEFINITIONS (fixed before the first real run, 2026-12-14; change them only by a dated note here)
=====================================================================================================
File universe. `git ls-files` (what a fresh clone sees). A directory "exists" when it holds at least one
tracked file. When the root is not a git checkout (the self-test fixture), every file on disk is tracked.

MOVED.json. Optional, repo root: {"old/path": "new/path", ...}. Keys may be files or directories (a
directory key moves everything under it). Every path check below (links, LEDGER.json `evidence` and
`reproduce`, questions.json anchors) resolves through it, following chains up to 20 steps. A key that
is itself still tracked is ignored for that path (the file was not moved after all).

Links. Inside link-bearing files (every tracked *.md, every llms.txt, docs/index.html):
  - markdown inline links and images `[text](target)` and reference definitions `[id]: target`, outside
    fenced code blocks and inline code spans;
  - `href="..."` in docs/index.html.
A link is a REPO link when it is relative (no scheme, not `#...`) or an absolute URL into this repo
(github.com/Dukotah/cicada3301/{blob,tree,raw}/master/..., raw.githubusercontent.com/Dukotah/cicada3301/
master/...). `#anchors` and `?queries` are stripped, %-escapes decoded. A leading `/` is the repo root.
A repo link is LIVE if it resolves (through MOVED.json) to a tracked file or a directory with tracked
files; otherwise DEAD. Pure `#anchor` links and external URLs are not checked (no network).

Graph. Nodes are repo paths. Each live repo link is an edge from the file that holds it. A link to a
directory D is an edge to D and, if D/README.md is tracked, an edge to D/README.md (GitHub renders it).
A file F is reached at hop h+1 when one of its ancestor directories is reached at hop h (you can list it).
Reachability = BFS from README.md (G2, baseline) or README.md and llms.txt (G6).

Front doors. README.md, AGENTS.md, CHALLENGES.md, CONTRIBUTING.md, llms.txt, and every tracked file
under docs/.

Sources of truth (G3).
  challenges   CHALLENGES.md "## At a glance" table. The challenge COUNT is the number of distinct
               challenge numbers >= 1 (C5 and C5b share number 5; C0, the grand prize, is not counted;
               struck/retired rows ARE counted, as CHALLENGES.md's own intro counts them). The RANGE max
               is the highest number. STRUCK = rows whose id is ~~struck~~; RETIRED = struck rows whose
               text says "retired". CROSSED = non-struck rows that say CROSSED / "crossed by" / "bound met by".
  ledger       liber-primus/LEDGER.json: total = len(entries), and `counts`.
  round        the highest N among liber-primus/analysis/round<N>* folders.
Claim probes (regexes; every match is compared with its source; case-insensitive):
  LEDGER-ROWS     "LEDGER.json`: 443 rows", "LEDGER.json (443 rows)", "420 -> 424 rows" (last number),
                  "N ledger rows|entries"                                       -> ledger total
  ROUND-CURRENT   "current through Round N", "as of <date> (Round N", "Status current as of <date> (Round N",
                  "Where it stands, <date> (Round N"                            -> latest round
  ROUND-PROGRESS  "Round N (is) in progress"                                    -> latest or latest+1
  ROUND-NEXT      "Round N next"                                                -> latest+1
  CHAL-COUNT      "<N|word> (open|bounded|public) challenges|problems" (not "... are crossed") -> count
  CHAL-CROSSED    "<N|word> (public) challenges are|have been crossed"           -> crossed count
  CHAL-RANGE      "C0-C<N>" (also en/em dash, "to")                             -> highest number
  CHAL-LISTS      CHALLENGES.md intro only: "<ids> already crossed" must equal CROSSED; "<id> is struck" /
                  "<id> retired" must be STRUCK
Scope: CHALLENGES.md is probed only in its intro (before the first "## " heading); docs/index.html is
probed on its text with tags removed; the other front doors in full.
NOT a stale claim (historical/superseded passages are part of the record and stay as written):
  - the match lies inside a ~~struck~~ span on its line;
  - the paragraph containing it opens (first 160 characters, before the match) with a marker:
    superseded / historical / kept for the record / frozen / archived, or a dated log entry `_YYYY-MM-DD..._:`;
  - it sits under a heading that carries one of those markers.
A dated status block that is NOT marked (e.g. a second "Where it stands" paragraph left live) does count:
the fix is to mark it, not to delete it.

G4 "where we are" docs. Tracked files whose basename matches PICKUP-HERE*.md, FINAL-SYNTHESIS*.md, or
SYNTHESIS*.md outside a round-level location (a path component round<N>... or a basename starting ROUND-).
Files under archive/ or corpus/ are copies of dead branches and count as historical by location. A doc
is HISTORICAL when its first 15 lines carry superseded / historical / frozen / archived / kept for the
record. Pass: exactly one live doc, and every other doc is historical or linked from the live one.

G5. No *.py directly in liber-primus/analysis/; every immediate subfolder of liber-primus/analysis/
holds a README.md. (The spec's "README naming its round, lane and ledger rows" is reported as info:
how many READMEs mention a LEDGER.json row id. It does not fail the gate.)

G6. challenges/c27/questions.json. For each question: its anchor resolves (MOVED.json), the anchor
contains the answer (some window of `answer_words` consecutive normalized words hashes to
`answer_sha256`), and the anchor is reachable from README.md or llms.txt within <= 3 link hops and
<= 150 KB of cumulative reading, where cumulative reading = bytes of every file read on the path,
the start file and the anchor included (Dijkstra on bytes, hop-capped; directory listings cost 0).

G7. docs/index.html: 0 dead repo links, a <meta name="viewport">, and a prefers-color-scheme: dark rule.
"Regenerated from the same sources" cannot be checked mechanically; it is printed as a manual-review item.

G0. Runs (from the repo root, timeouts) liber-primus/tests/validate.py, liber-primus/analysis/handoff/
check_consistency.py and liber-primus/analysis/handoff/validate_ledger.py: each must exit 0 (--fast
skips them and says so). Every LEDGER.json `evidence` path and every repo path in a `reproduce`
command must resolve: against the repo root, liber-primus/, the row's lane folders
(round<R>/<lane>*, as validate_ledger.py does) and any `cd <dir>` in the command, through MOVED.json,
with * globs. Paths that do not resolve but are git-ignored are derived data, ignored by design
(CLAUDE.md), and reported as info. Tokens following an output flag (-o, >, --out, --json, ...) are
outputs, not inputs, and are skipped. With --base REV, every file deleted since REV must be a MOVED.json
key whose target resolves (rule 1: nothing in the record is deleted).
=====================================================================================================
"""
import argparse
import fnmatch
import hashlib
import heapq
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from collections import defaultdict, deque
from urllib.parse import unquote

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
QUESTIONS_REL = "challenges/c27/questions.json"

FRONT_DOORS = ["README.md", "AGENTS.md", "CHALLENGES.md", "CONTRIBUTING.md", "llms.txt"]
G3_DOORS = ["README.md", "AGENTS.md", "CHALLENGES.md", "llms.txt", "docs/index.html", "CONTRIBUTING.md"]
G1_REPO_WIDE_MAX = 0.01
G2_MAX_HOPS = 4
G6_MAX_HOPS = 3
G6_MAX_BYTES = 150 * 1024
G0_SCRIPTS = [
    ("validate.py", ["liber-primus/tests/validate.py"], 300),
    ("check_consistency.py", ["liber-primus/analysis/handoff/check_consistency.py"], 600),
    ("validate_ledger.py", ["liber-primus/analysis/handoff/validate_ledger.py"], 600),
]
SELF_URL = re.compile(
    r"^https?://(?:www\.)?(?:github\.com/Dukotah/cicada3301/(?:blob|tree|raw)/master/|"
    r"raw\.githubusercontent\.com/Dukotah/cicada3301/master/)(.*)$", re.I)
MARKER = re.compile(r"(?i)supersed|historical|kept for the record|\bfrozen\b|\barchived\b")
DATED_LOG = re.compile(r"_\d{4}-\d{2}-\d{2}[^_\n]{0,80}_\s*:")
NUMWORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen twenty".split())}
NUMWORDS.update({"twenty-" + w: 20 + i for w, i in list(NUMWORDS.items()) if 1 <= i <= 9})
NUMWORDS.update({"thirty": 30})
NUM_RE = r"(\d+|" + "|".join(sorted(map(re.escape, NUMWORDS), key=len, reverse=True)) + r")"


def norm_answer(s):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s.lower())).strip()


def to_int(tok):
    tok = tok.lower().replace(",", "")
    return int(tok) if tok.isdigit() else NUMWORDS.get(tok)


# ------------------------------------------------------------------------------------------------
# the repo model
# ------------------------------------------------------------------------------------------------
class Repo:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.is_git = os.path.isdir(os.path.join(self.root, ".git")) or self._git_ok()
        if self.is_git:
            out = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files", "-z"], cwd=self.root,
                                 capture_output=True, check=True).stdout.decode("utf-8", "replace")
            self.files = [f for f in out.split("\0") if f]
        else:
            self.files = []
            for dp, dns, fns in os.walk(self.root):
                dns[:] = [d for d in dns if d not in (".git", "__pycache__")]
                for fn in fns:
                    self.files.append(os.path.relpath(os.path.join(dp, fn), self.root).replace(os.sep, "/"))
        self.files.sort()
        self.fileset = set(self.files)
        self.dirs = set()
        for f in self.files:
            parts = f.split("/")
            for i in range(1, len(parts)):
                self.dirs.add("/".join(parts[:i]))
        self.moved = {}
        mp = os.path.join(self.root, "MOVED.json")
        if os.path.exists(mp):
            raw = json.load(open(mp, encoding="utf-8"))
            self.moved = {k.strip("/"): v.strip("/") for k, v in raw.items() if not k.startswith("_")}
        self._text = {}
        self._links = None

    def _git_ok(self):
        try:
            r = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=self.root, capture_output=True)
            return r.returncode == 0 and os.path.abspath(r.stdout.decode().strip()) == self.root
        except OSError:
            return False

    def exists(self, p):
        return p in self.fileset or p in self.dirs

    def resolve(self, p):
        """Repo path -> live tracked path (file or dir) through MOVED.json, or None."""
        p = p.strip("/")
        for _ in range(20):
            if p == "" or self.exists(p):
                return p if p else None
            if p in self.moved:
                p = self.moved[p]
                continue
            hit = None
            for old in self.moved:
                if p.startswith(old + "/") and (hit is None or len(old) > len(hit)):
                    hit = old
            if hit is None:
                return None
            p = self.moved[hit] + p[len(hit):]
        return None

    def resolve_glob(self, pattern):
        """Glob over tracked paths (after MOVED.json on the literal prefix)."""
        if not any(c in pattern for c in "*?["):
            return self.resolve(pattern)
        pre = re.split(r"[*?\[]", pattern, maxsplit=1)[0]
        pdir = pre.rsplit("/", 1)[0] if "/" in pre else ""
        rd = self.resolve(pdir) if pdir else ""
        if pdir and rd is None:
            return None
        pat = (rd + pattern[len(pdir):]) if pdir else pattern
        for f in self.files:
            if fnmatch.fnmatchcase(f, pat):
                return f
        for d in self.dirs:
            if fnmatch.fnmatchcase(d, pat.rstrip("/")):
                return d
        return None

    def size(self, p):
        try:
            return os.path.getsize(os.path.join(self.root, p))
        except OSError:
            return 0

    def text(self, p):
        if p not in self._text:
            try:
                self._text[p] = open(os.path.join(self.root, p), encoding="utf-8", errors="replace").read()
            except OSError:
                self._text[p] = None
        return self._text[p]

    def ignored(self, paths):
        """Subset of paths git would ignore (derived data). Empty outside a git checkout."""
        if not paths:
            return set()
        if not self.is_git:  # fixture: plain fnmatch over root .gitignore lines
            gi = self.text(".gitignore") or ""
            pats = [l.strip() for l in gi.split("\n") if l.strip() and not l.startswith("#")]
            return {p for p in paths if any(fnmatch.fnmatch(os.path.basename(p), q) or fnmatch.fnmatch(p, q)
                                            for q in pats)}
        paths = [p for p in paths if p and not p.startswith(("/", "..")) and "\n" not in p]
        r = subprocess.run(["git", "check-ignore", "--no-index", "--stdin"], cwd=self.root,
                           input="\n".join(paths).encode(), capture_output=True)
        return set(r.stdout.decode("utf-8", "replace").split("\n")) - {""}

    # --- links -----------------------------------------------------------------------------------
    def link_sources(self):
        return [f for f in self.files
                if f.endswith(".md") or os.path.basename(f) == "llms.txt" or f == "docs/index.html"]

    def links(self):
        """{source: [(line, raw, kind, resolved_target_or_None)]}, kind in relative|selfurl."""
        if self._links is not None:
            return self._links
        out = {}
        for src in self.link_sources():
            t = self.text(src)
            if t is None:
                continue
            res = []
            for line, raw in extract_links(src, t):
                kind, target = classify(src, raw)
                if kind is None:
                    continue
                res.append((line, raw, kind, target, self.resolve(target) if target is not None else None))
            out[src] = res
        self._links = out
        return out

    def graph(self):
        """Adjacency {node: set(nodes)} over live links (dir links also -> dir/README.md)."""
        adj = defaultdict(set)
        for src, ls in self.links().items():
            for _l, _r, _k, _t, tgt in ls:
                if tgt is None:
                    continue
                adj[src].add(tgt)
                if tgt in self.dirs:
                    rd = self.resolve(tgt + "/README.md")
                    if rd:
                        adj[src].add(rd)
        return adj

    def bfs(self, starts, max_hops=None):
        adj = self.graph()
        dist = {}
        q = deque()
        for s in starts:
            if s in self.fileset:
                dist[s] = 0
                q.append(s)
        while q:
            u = q.popleft()
            if max_hops is not None and dist[u] >= max_hops:
                continue
            for v in adj.get(u, ()):
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)
        return dist

    def eff_dist(self, dist, p):
        """Hop distance of p, allowing 'listed from a reached ancestor directory' (+1)."""
        best = dist.get(p)
        parts = p.split("/")
        for i in range(1, len(parts)):
            d = "/".join(parts[:i])
            if d in dist and (best is None or dist[d] + 1 < best):
                best = dist[d] + 1
        return best


FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"(`+)(.+?)\1")
MD_LINK = re.compile(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)")
MD_REF = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s|$)")
HREF = re.compile(r"""href\s*=\s*["']([^"']+)["']""", re.I)


def extract_links(src, text):
    out = []
    if src.endswith(".html"):
        for i, line in enumerate(text.split("\n"), 1):
            for m in HREF.finditer(line):
                out.append((i, m.group(1)))
        return out
    in_fence = False
    for i, line in enumerate(text.split("\n"), 1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        line = INLINE_CODE.sub(lambda m: " " * len(m.group(0)), line)
        for m in MD_LINK.finditer(line):
            out.append((i, m.group(1)))
        m = MD_REF.match(line)
        if m:
            out.append((i, m.group(1)))
    return out


def classify(src, raw):
    """-> (kind, repo_path) ; kind None = not a repo link (external / anchor-only / empty)."""
    raw = raw.strip()
    if not raw or raw.startswith("#"):
        return None, None
    m = SELF_URL.match(raw)
    if m:
        p = m.group(1)
        kind = "selfurl"
        base = ""
    elif re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", raw) or raw.startswith("//"):
        return None, None
    else:
        p = raw
        kind = "relative"
        base = os.path.dirname(src)
    p = unquote(p.split("#", 1)[0].split("?", 1)[0])
    if not p:
        return None, None
    if p.startswith("/"):
        joined = p.lstrip("/")
    else:
        joined = os.path.join(base, p) if base else p
    joined = os.path.normpath(joined).replace(os.sep, "/")
    if joined == ".":
        joined = ""
    if joined.startswith(".."):
        return kind, "\0outside-repo"
    return kind, joined


# ------------------------------------------------------------------------------------------------
# sources of truth
# ------------------------------------------------------------------------------------------------
def challenge_truth(repo):
    t = repo.text("CHALLENGES.md") or ""
    lines = t.split("\n")
    rows = {}
    in_table = False
    for line in lines:
        if line.startswith("## At a glance"):
            in_table = True
            continue
        if in_table and line.startswith("## "):
            break
        if not in_table or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        m = re.match(r"^[~*_\s]*C(\d+)(b?)[~*_\s]*$", cells[0])
        if not m:
            continue
        cid = "C%s%s" % (m.group(1), m.group(2))
        rows[cid] = {"num": int(m.group(1)), "struck": "~~" in cells[0], "text": line,
                     "checker": cells[4] if len(cells) > 4 else ""}
    nums = {r["num"] for r in rows.values() if r["num"] >= 1}
    struck = {c for c, r in rows.items() if r["struck"]}
    retired = {c for c in struck if re.search(r"(?i)retired", rows[c]["text"])}
    crossed = {c for c, r in rows.items() if not r["struck"]
               and re.search(r"(?<!provisionally )(?:CROSSED|crossed by|bound met by)", r["text"])}
    return {"rows": rows, "count": len(nums), "max": max(nums) if nums else 0,
            "struck": sorted(struck), "retired": sorted(retired), "crossed": sorted(crossed,
                                                                                    key=lambda c: (int(re.sub(r"\D", "", c)), c))}


def ledger(repo):
    p = repo.resolve("liber-primus/LEDGER.json")
    if not p:
        return None
    return json.load(open(os.path.join(repo.root, p), encoding="utf-8"))


def latest_round(repo):
    best = 0
    for d in repo.dirs:
        m = re.match(r"^liber-primus/analysis/round(\d+)[^/]*$", d)
        if m:
            best = max(best, int(m.group(1)))
    return best


# ------------------------------------------------------------------------------------------------
# G3 probes
# ------------------------------------------------------------------------------------------------
PROBES = [
    ("LEDGER-ROWS", re.compile(r"LEDGER\.json`?\)?[\s`:(]{0,4}(?:[\d,]+\s*(?:→|->)\s*)?(\d[\d,]*)\s+(?:rows|entries)\b", re.I), "ledger"),
    ("LEDGER-ROWS", re.compile(r"\b(\d[\d,]*)\s+ledger\s+(?:rows|entries)\b", re.I), "ledger"),
    ("ROUND-CURRENT", re.compile(r"current through\s+[*_]*\s*Round\s+(\d+)", re.I), "round"),
    ("ROUND-CURRENT", re.compile(r"(?:as of|Where it stands,)\s+\d{4}-\d{2}-\d{2}\s*\(\s*[*_]*\s*Round\s+(\d+)", re.I), "round"),
    ("ROUND-PROGRESS", re.compile(r"\bRound\s+(\d+)\s+(?:is\s+)?in progress", re.I), "round_progress"),
    ("ROUND-NEXT", re.compile(r"\bRound\s+(\d+)\s+next\b", re.I), "round_next"),
    ("CHAL-CROSSED", re.compile(r"\b" + NUM_RE + r"\s+(?:public\s+)?challenges\s+(?:are|have been)\s+crossed", re.I), "crossed"),
    ("CHAL-COUNT", re.compile(r"\b" + NUM_RE + r"\s+(?:open\s+|bounded\s+|public\s+)?(?:challenges|problems)\b(?!\s+(?:are|have been)\s+crossed)", re.I), "count"),
    ("CHAL-RANGE", re.compile(r"\bC0\s*(?:-|–|—|to)\s*C(\d+)\b"), "max"),
]


def _strike_spans(line):
    return [(m.start(), m.end()) for m in re.finditer(r"~~.+?~~", line)]


def doc_lines_for_g3(repo, doc):
    t = repo.text(doc)
    if t is None:
        return []
    if doc.endswith(".html"):
        t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", lambda m: "\n" * m.group(0).count("\n"), t)
        t = re.sub(r"<[^>]+>", " ", t)
    lines = t.split("\n")
    if doc == "CHALLENGES.md":
        for i, l in enumerate(lines):
            if i > 0 and l.startswith("## "):
                lines = lines[:i]
                break
    return lines


def exempt_map(lines):
    """Per line: (paragraph start text, heading-exempt flag)."""
    para_start, heading_ex = [], []
    cur_start, cur_heading = "", False
    blank = True
    for l in lines:
        s = l.strip()
        bare = s.lstrip(">").strip()
        if s.startswith("#"):
            cur_heading = bool(MARKER.search(s))
            blank = True
            para_start.append(s)
            heading_ex.append(cur_heading)
            continue
        if not bare:
            blank = True
            para_start.append("")
            heading_ex.append(cur_heading)
            continue
        if blank:
            cur_start = bare
            blank = False
        para_start.append(cur_start)
        heading_ex.append(cur_heading)
    return para_start, heading_ex


def is_exempt(line, pos, pstart, heading_ex):
    if heading_ex:
        return "under a superseded/historical heading"
    for a, b in _strike_spans(line):
        if a <= pos < b:
            return "struck through"
    head = pstart[:160]
    same_para_line = line.lstrip("> ").strip()
    # marker must precede the match when the match is on the paragraph's first line
    limit = len(head)
    if same_para_line and head and same_para_line.startswith(head[:40]):
        offset = line.find(same_para_line[:20])
        limit = min(limit, max(0, pos - max(offset, 0)))
    if MARKER.search(head[:limit]) or DATED_LOG.search(head[:limit]):
        return "paragraph marked historical/superseded or a dated log entry"
    return None


def g3_claims(repo):
    ch = challenge_truth(repo)
    led = ledger(repo)
    lr = latest_round(repo)
    truth = {"ledger": len(led["entries"]) if led else None, "round": lr, "count": ch["count"],
             "max": ch["max"], "crossed": len(ch["crossed"])}
    stale, ok, exempt = [], [], []
    for doc in G3_DOORS:
        lines = doc_lines_for_g3(repo, doc)
        if not lines:
            continue
        pst, hx = exempt_map(lines)
        for i, line in enumerate(lines):
            seen = set()
            for name, rx, src in PROBES:
                for m in rx.finditer(line):
                    if (m.start(), name) in seen or any(abs(m.start() - s) < 3 and n == name for s, n in seen):
                        continue
                    seen.add((m.start(), name))
                    val = to_int(m.group(1))
                    if val is None:
                        continue
                    if src == "round_progress":
                        good, want = val in (lr, lr + 1), "%d or %d" % (lr, lr + 1)
                    elif src == "round_next":
                        good, want = val == lr + 1, str(lr + 1)
                    else:
                        good, want = val == truth[src], str(truth[src])
                    rec = {"doc": doc, "line": i + 1, "probe": name, "claim": m.group(0).strip()[:90],
                           "value": val, "truth": want}
                    if good:
                        ok.append(rec)
                        continue
                    why = is_exempt(line, m.start(), pst[i], hx[i])
                    if why:
                        rec["exempt"] = why
                        exempt.append(rec)
                    else:
                        stale.append(rec)
    # CHALLENGES.md intro lists
    intro = "\n".join(doc_lines_for_g3(repo, "CHALLENGES.md"))
    intro_flat = re.sub(r"\s+", " ", intro)
    m = re.search(r"((?:C\d+b?(?:,\s*|\s+and\s+))*C\d+b?)\s+already crossed", intro_flat)
    if m:
        said = set(re.findall(r"C\d+b?", m.group(1)))
        rec = {"doc": "CHALLENGES.md", "line": 0, "probe": "CHAL-LISTS", "claim": m.group(0)[:90],
               "value": sorted(said), "truth": ch["crossed"]}
        (ok if said == set(ch["crossed"]) else stale).append(rec)
    said_struck = set(re.findall(r"(C\d+b?) is struck", intro_flat)) | set(re.findall(r"(C\d+b?) retired", intro_flat))
    if said_struck:
        rec = {"doc": "CHALLENGES.md", "line": 0, "probe": "CHAL-LISTS", "claim": "struck/retired: " + ", ".join(sorted(said_struck)),
               "value": sorted(said_struck), "truth": ch["struck"]}
        (ok if said_struck == set(ch["struck"]) else stale).append(rec)
    return truth, ch, stale, ok, exempt


# ------------------------------------------------------------------------------------------------
# gates
# ------------------------------------------------------------------------------------------------
def result(gate, passed, summary, details=None, info=None, manual=None):
    return {"gate": gate, "pass": bool(passed), "summary": summary, "details": details or [],
            "info": info or [], "manual": manual or []}


def is_front_door(p):
    return p in FRONT_DOORS or p.startswith("docs/")


def link_stats(repo):
    total = dead = 0
    rel_md_total = rel_md_dead = 0
    dead_list = []
    for src, ls in repo.links().items():
        for line, raw, kind, target, tgt in ls:
            total += 1
            live = tgt is not None
            if not live:
                dead += 1
                dead_list.append((src, line, raw))
            if kind == "relative" and src.endswith(".md"):
                rel_md_total += 1
                rel_md_dead += (not live)
    return {"total": total, "dead": dead, "rel_md_total": rel_md_total, "rel_md_dead": rel_md_dead,
            "dead_list": dead_list}


def gate_g1(repo, opts):
    st = link_stats(repo)
    fd = [(s, l, r) for s, l, r in st["dead_list"] if is_front_door(s)]
    rate = st["dead"] / st["total"] if st["total"] else 0.0
    ok = not fd and rate <= G1_REPO_WIDE_MAX
    by_src = defaultdict(int)
    for s, _l, _r in st["dead_list"]:
        by_src[s] += 1
    top = sorted(by_src.items(), key=lambda kv: -kv[1])[:10]
    det = ["front door dead: %s:%d -> %s" % x for x in fd[:40]]
    if len(fd) > 40:
        det.append("... and %d more front-door dead links" % (len(fd) - 40))
    det += ["most dead links: %s (%d)" % kv for kv in top]
    return result("G1", ok, "%d dead front-door links (need 0); repo-wide %d/%d dead = %.1f%% (need <= %.0f%%)"
                  % (len(fd), st["dead"], st["total"], 100 * rate, 100 * G1_REPO_WIDE_MAX), det)


def ledger_paths(repo, led):
    """-> list of (entry_id, field, raw, resolved_or_None)."""
    out = []
    if not led:
        return out
    tracked_dirs = sorted(repo.dirs)
    for e in led.get("entries", []):
        eid = e.get("id", "?")
        bases = ["", "liber-primus", "liber-primus/analysis"]
        rnd, lane = str(e.get("round") or ""), str(e.get("lane") or "")
        if rnd:
            for rb in {rnd, re.match(r"^[\w]*", rnd).group(0)}:
                if not rb:
                    continue
                b = "liber-primus/analysis/round" + rb
                bases.append(b)
                bases += [d for d in tracked_dirs if d.startswith(b + "-") or d.startswith(b + "_")]
                if lane:
                    bases += [d for d in tracked_dirs if d.startswith(b + "/" + lane)]
        if "/" in lane:
            lb = "liber-primus/analysis/" + lane
            bases += [d for d in tracked_dirs if d == lb or d.startswith(lb + "-")]
        ev = e.get("evidence") or []
        if isinstance(ev, str):
            ev = [ev]
        for item in ev:
            if not isinstance(item, str):
                continue
            for p in evidence_tokens(item):
                out.append((eid, "evidence", p, _resolve_in(repo, p, bases), tuple(bases)))
        rep = e.get("reproduce")
        if isinstance(rep, str) and rep.strip() and is_command(rep):
            for tok, tbases in reproduce_tokens(rep, bases):
                out.append((eid, "reproduce", tok, _resolve_in(repo, tok, tbases), tuple(tbases)))
    return out


CMD_START = re.compile(r"^\s*(?:[A-Z_]+=\S+\s+)*(?:cd|python3?|bash|sh|gcc|cc|make|pytest|lake|node|go|cargo|\./|"
                       r"liber-primus/|challenges/|analysis/)")


def is_command(s):
    """A `reproduce` value is parsed for paths only when it is a shell command; prose is skipped."""
    return bool(CMD_START.match(s))


def evidence_tokens(item):
    """Path tokens of one `evidence` string. Most are a bare path; some carry ':line-ranges', '#anchors'
    or trailing notes ('PREREG.md:59-76; round10/L2-map/results.json G1,M1')."""
    item = item.strip()
    if not item or re.match(r"^[a-z]+://", item):
        return []
    out = []
    for part in re.split(r"[;,]\s+|\s+", item):
        part = part.split("#", 1)[0].strip("()`'\"")
        part = re.sub(r":[\d\-,]+$", "", part)
        if not part or part in ("/", ".", "..") or re.match(r"^[a-z]+://", part):
            continue
        if part.startswith("-") or not PATHLIKE.match(part):
            continue
        if re.search(r"\.[A-Za-z0-9]{1,6}$", part) or part.endswith("/") or "*" in part or \
                re.match(r"^(liber-primus|analysis|challenges|round\d+\w*|docs|archive|corpus|research)/\w", part):
            out.append(part)
    if not out and PATHLIKE.match(item):
        out.append(item)
    return out


def ignore_candidates(p, bases):
    """Where an unresolved path would live (for the git-ignore test): every base whose join has a live parent."""
    out = []
    for b in bases:
        c = os.path.normpath(os.path.join(b, p)).replace(os.sep, "/") if b else os.path.normpath(p).replace(os.sep, "/")
        if not c.startswith("..") and c not in ("", "."):
            out.append(c)
    return out


def _resolve_in(repo, p, bases):
    p = p.strip().lstrip("./") if p.startswith("./") else p.strip()
    for b in bases:
        cand = os.path.normpath(os.path.join(b, p)).replace(os.sep, "/") if b else os.path.normpath(p).replace(os.sep, "/")
        if cand.startswith(".."):
            continue
        r = repo.resolve_glob(cand)
        if r:
            return r
    return None


OUT_FLAGS = {"-o", ">", ">>", "--out", "--output", "--json", "--out-dir", "--outdir", "-O", "--save", "--log",
             "--state", "--checkpoint", "--store", "--report", "--write", "2>", "2>>", "&>", "tee"}
PATHLIKE = re.compile(r"^[\w.\-/*\[\]]+$")
EXTS = (".py", ".md", ".json", ".jsonl", ".c", ".h", ".sh", ".txt", ".csv", ".tsv", ".lean", ".rs", ".go", ".js")


def reproduce_tokens(cmd, bases):
    """Input-path tokens of a reproduce command, with the bases they resolve against."""
    out = []
    cmd = re.sub(r"\([^()]*\s[^()]*\)", " ", cmd)  # prose parentheticals: "(blind reads are agent input)"
    try:
        toks = shlex.split(cmd, comments=True, posix=True)
    except ValueError:
        toks = cmd.split("#", 1)[0].split()
    cds = []
    prev = None
    for t in toks:
        if t in ("&&", ";", "||", "|"):
            prev = t
            continue
        t2 = t.strip("();,`'\"")
        if t2.startswith("--") and "=" in t2:
            flag, t2 = t2.split("=", 1)
            if flag in OUT_FLAGS:
                prev = flag
                continue
        if prev == "cd":
            cds.append(t2)
            prev = t2
            continue
        if prev in OUT_FLAGS or t2.startswith(">"):
            prev = t2
            continue
        prev = t2
        if not re.search(r"[A-Za-z0-9]", t2) or t2.startswith("-") or "$" in t2 or "<" in t2 or "{" in t2 or "=" in t2:
            continue
        if not PATHLIKE.match(t2) or re.match(r"^\d", t2):
            continue
        if "/" in t2:
            if not (t2.endswith("/") or os.path.splitext(t2.rstrip("/"))[1] or "*" in t2):
                continue
        elif not (t2.endswith(EXTS) and cds):
            continue
        tb = list(bases)
        for c in cds:
            for b in list(bases[:2]):
                tb.append(os.path.normpath(os.path.join(b, c)).replace(os.sep, "/") if b else c)
        out.append((t2, tb))
    return out


def gate_g0(repo, opts):
    det, info = [], []
    ok = True
    runs = []
    if opts.get("fast"):
        info.append("--fast: validate.py, check_consistency.py and validate_ledger.py NOT run")
    else:
        for name, argv, tmo in G0_SCRIPTS:
            path = repo.resolve(argv[0])
            if not path:
                ok = False
                det.append("%s: not found" % name)
                runs.append({"script": name, "exit": None})
                continue
            t0 = time.time()
            try:
                r = subprocess.run([sys.executable, path] + argv[1:], cwd=repo.root, capture_output=True,
                                   timeout=tmo)
                code = r.returncode
                tail = (r.stdout + r.stderr).decode("utf-8", "replace").strip().split("\n")[-1:]
            except subprocess.TimeoutExpired:
                code, tail = "timeout", ["timed out after %ds" % tmo]
            runs.append({"script": name, "exit": code, "seconds": round(time.time() - t0, 1)})
            if code != 0:
                ok = False
                det.append("%s: exit %s (%s)" % (name, code, tail[0][:120] if tail else ""))
            else:
                info.append("%s: exit 0 in %.1fs" % (name, time.time() - t0))
    led = ledger(repo)
    if led is None:
        ok = False
        det.append("liber-primus/LEDGER.json not found")
    lp = ledger_paths(repo, led)
    unresolved = [x for x in lp if x[3] is None]
    cands = {x: ignore_candidates(x[2], x[4]) for x in unresolved}
    ign = repo.ignored(sorted({c for cs in cands.values() for c in cs if "*" not in c}))
    derived = [x for x in unresolved if any(c in ign for c in cands[x])
               or any("*" in c and repo.ignored([c.replace("*", "x")]) for c in cands[x])]
    missing = [x for x in unresolved if x not in derived]
    if missing:
        ok = False
    det += ["ledger %s path does not resolve: [%s] %s" % (f, eid, p) for eid, f, p, _r, _b in missing[:40]]
    if len(missing) > 40:
        det.append("... and %d more unresolved ledger paths" % (len(missing) - 40))
    info.append("ledger paths checked: %d (%d evidence, %d reproduce); unresolved %d; git-ignored derived %d"
                % (len(lp), sum(1 for x in lp if x[1] == "evidence"), sum(1 for x in lp if x[1] == "reproduce"),
                   len(missing), len(derived)))
    if opts.get("base"):
        r = subprocess.run(["git", "diff", "--name-only", "--diff-filter=D", opts["base"], "--"], cwd=repo.root,
                           capture_output=True)
        deleted = [l for l in r.stdout.decode().split("\n") if l]
        bad = [d for d in deleted if repo.resolve(d) is None]
        if bad:
            ok = False
            det += ["deleted since %s with no MOVED.json entry: %s" % (opts["base"], d) for d in bad[:40]]
        info.append("files deleted since %s: %d, unaccounted for: %d" % (opts["base"], len(deleted), len(bad)))
    else:
        info.append("rule 1 (no deletions) not checked: pass --base <rev> (e.g. origin/master) on a PR")
    summ = "%s; %d ledger paths unresolved" % (
        "subprocesses skipped (--fast)" if opts.get("fast") else
        ", ".join("%s=%s" % (x["script"], x["exit"]) for x in runs), len(missing))
    return result("G0", ok, summ, det, info)


def gate_g2(repo, opts):
    dist = repo.bfs(["README.md"])
    det = []
    # round folders
    rounds = sorted({d for d in repo.dirs if re.match(r"^liber-primus/analysis/round\d+[^/]*$", d)},
                    key=lambda d: (int(re.search(r"round(\d+)", d).group(1)), d))
    bad_rounds = []
    for d in rounds:
        cands = [dist.get(d), dist.get(d + "/README.md"), dist.get(d + "/SYNTHESIS.md")]
        par = repo.eff_dist(dist, d)
        cands.append(par)
        best = min([c for c in cands if c is not None], default=None)
        if best is None or best > G2_MAX_HOPS:
            bad_rounds.append((d, best))
    # challenges
    ch = challenge_truth(repo)
    bad_ch = []
    cd = dist.get("CHALLENGES.md")
    for cid, r in sorted(ch["rows"].items(), key=lambda kv: (kv[1]["num"], kv[0])):
        paths = [p for p in re.findall(r"`([^`]+)`", r["checker"]) if repo.resolve(p.split()[0])]
        if not paths:
            best = cd
        else:
            best = min([x for x in (repo.eff_dist(dist, repo.resolve(p.split()[0])) for p in paths) if x is not None],
                       default=None)
        if best is None or best > G2_MAX_HOPS:
            bad_ch.append((cid, paths[0] if paths else "CHALLENGES.md", best))
    # ledger-cited files
    led = ledger(repo)
    cited = sorted({x[3] for x in ledger_paths(repo, led) if x[3] and x[1] == "evidence" and x[3] in repo.fileset})
    bad_led = [(p, repo.eff_dist(dist, p)) for p in cited
               if (repo.eff_dist(dist, p) is None or repo.eff_dist(dist, p) > G2_MAX_HOPS)]
    ok = not bad_rounds and not bad_ch and not bad_led
    det += ["round folder unreachable in <=%d hops: %s (best %s)" % (G2_MAX_HOPS, d, b) for d, b in bad_rounds[:30]]
    det += ["challenge %s: %s unreachable (best %s)" % x for x in bad_ch[:30]]
    det += ["ledger-cited file unreachable: %s (best %s)" % x for x in bad_led[:20]]
    if len(bad_led) > 20:
        det.append("... and %d more ledger-cited files" % (len(bad_led) - 20))
    return result("G2", ok, "round folders %d/%d, challenges %d/%d, ledger-cited files %d/%d reachable in <= %d hops"
                  % (len(rounds) - len(bad_rounds), len(rounds), len(ch["rows"]) - len(bad_ch), len(ch["rows"]),
                     len(cited) - len(bad_led), len(cited), G2_MAX_HOPS), det)


def gate_g3(repo, opts):
    truth, ch, stale, ok_claims, exempt = g3_claims(repo)
    det = ["%s:%s [%s] \"%s\" -> says %s, source says %s" % (r["doc"], r["line"], r["probe"], r["claim"],
                                                              r["value"], r["truth"]) for r in stale]
    info = ["truth: %d challenges (C1-C%d; struck %s; crossed %d: %s), ledger %s rows, latest round %d"
            % (truth["count"], truth["max"], ",".join(ch["struck"]), truth["crossed"], ",".join(ch["crossed"]),
               truth["ledger"], truth["round"]),
            "claims matching their source: %d; historical/superseded claims ignored: %d" % (len(ok_claims), len(exempt))]
    return result("G3", not stale, "%d stale front-door claims" % len(stale), det, info)


PICKUP_NAME = re.compile(r"^(PICKUP-HERE.*|FINAL-SYNTHESIS.*|SYNTHESIS.*)\.md$", re.I)


def where_docs(repo):
    out = []
    for f in repo.files:
        b = os.path.basename(f)
        if not PICKUP_NAME.match(b):
            continue
        if not b.upper().startswith(("PICKUP", "FINAL-SYNTHESIS")):
            if re.search(r"(^|/)round\d", f) or b.upper().startswith("ROUND-"):
                continue
            if re.search(r"(^|/)round[-_]?\d", f, re.I):
                continue
        out.append(f)
    return out


def doc_is_historical(repo, f):
    if f.startswith(("archive/", "corpus/")):
        return "archived copy (by location)"
    head = "\n".join((repo.text(f) or "").split("\n")[:15])
    m = MARKER.search(head)
    return ("banner: '%s'" % m.group(0)) if m else None


def gate_g4(repo, opts):
    docs = where_docs(repo)
    live, hist = [], {}
    for f in docs:
        h = doc_is_historical(repo, f)
        (hist.__setitem__(f, h) if h else live.append(f))
    det, info = [], []
    ok = len(live) == 1
    if len(live) != 1:
        det.append("live 'where we are' docs: %d (need exactly 1): %s" % (len(live), ", ".join(live) or "none"))
    if live:
        adj = repo.graph()
        for L in live:
            unl = [f for f in live if f != L and f not in adj.get(L, set())]
            if len(live) > 1:
                det.append("if %s were the live one, unlinked and unmarked: %s" % (L, ", ".join(unl) or "none"))
        if len(live) == 1:
            dist = repo.bfs(["README.md"])
            info.append("live doc: %s (README.md hop distance: %s)" % (live[0], dist.get(live[0])))
    for f, h in sorted(hist.items()):
        info.append("historical: %s (%s)" % (f, h))
    return result("G4", ok, "%d 'where we are' docs, %d live, %d historical" % (len(docs), len(live), len(hist)),
                  det, info)


def gate_g5(repo, opts):
    A = "liber-primus/analysis"
    loose = [f for f in repo.files if f.startswith(A + "/") and "/" not in f[len(A) + 1:]]
    loose_py = [f for f in loose if f.endswith(".py")]
    subs = sorted({f[len(A) + 1:].split("/")[0] for f in repo.files if f.startswith(A + "/") and "/" in f[len(A) + 1:]})
    no_readme = [s for s in subs if (A + "/" + s + "/README.md") not in repo.fileset]
    rowref = 0
    led = ledger(repo)
    ids = {e.get("id") for e in (led or {}).get("entries", []) if e.get("id")}
    id_rx = re.compile(r"\b(" + "|".join(sorted(map(re.escape, ids), key=len, reverse=True)) + r")\b") if ids else None
    for s in subs:
        t = repo.text(A + "/" + s + "/README.md")
        if t and id_rx and id_rx.search(t):
            rowref += 1
    ok = not loose_py and not no_readme
    det = ["loose script: %s" % f for f in loose_py[:20]]
    if len(loose_py) > 20:
        det.append("... and %d more loose .py" % (len(loose_py) - 20))
    det += ["no README.md: %s/%s/" % (A, s) for s in no_readme]
    info = ["loose files of any kind at %s/: %d" % (A, len(loose)),
            "subfolder READMEs naming a LEDGER.json row id: %d/%d (spec asks for this; not gated)"
            % (rowref, len(subs) - len(no_readme))]
    return result("G5", ok, "%d loose .py at analysis root; %d/%d analysis subfolders lack a README.md"
                  % (len(loose_py), len(no_readme), len(subs)), det, info)


def anchor_has_answer(repo, path, q):
    t = repo.text(path)
    if t is None:
        return False
    words = norm_answer(t).split()
    k = int(q.get("answer_words") or 0)
    want = q.get("answer_sha256", "")
    if k <= 0:
        return False
    for i in range(0, max(0, len(words) - k + 1)):
        if hashlib.sha256(" ".join(words[i:i + k]).encode()).hexdigest() == want:
            return True
    return False


def cheapest_paths(repo, starts, max_hops):
    """Dijkstra over (node, hops) on cumulative bytes read. -> {(node,hops): (cost, prev_state)}"""
    adj = repo.graph()
    best = {}
    pq = []
    for s in starts:
        if s in repo.fileset:
            st = (s, 0)
            best[st] = (repo.size(s), None)
            heapq.heappush(pq, (repo.size(s), s, 0))
    while pq:
        c, u, h = heapq.heappop(pq)
        if best.get((u, h), (None,))[0] != c or h >= max_hops:
            continue
        for v in adj.get(u, ()):
            nc = c + (0 if v in repo.dirs else repo.size(v))
            st = (v, h + 1)
            if st not in best or nc < best[st][0]:
                best[st] = (nc, (u, h))
                heapq.heappush(pq, (nc, v, h + 1))
    return best


def path_to(best, st):
    out = []
    while st:
        out.append(st[0])
        st = best[st][1]
    return list(reversed(out))


def gate_g6(repo, opts):
    qp = opts.get("questions") or os.path.join(repo.root, QUESTIONS_REL)
    if not os.path.exists(qp):
        return result("G6", False, "questions file missing: %s" % qp)
    qs = json.load(open(qp, encoding="utf-8"))["questions"]
    best = cheapest_paths(repo, ["README.md", "llms.txt"], G6_MAX_HOPS)
    det, info, passed = [], [], 0
    for q in qs:
        a = repo.resolve(q["anchor"])
        if not a or a not in repo.fileset:
            det.append("%s anchor missing: %s" % (q["id"], q["anchor"]))
            continue
        if not anchor_has_answer(repo, a, q):
            det.append("%s anchor %s does not contain the hashed answer" % (q["id"], a))
            continue
        cands = []
        for (n, h), (c, _p) in best.items():
            if n == a:
                cands.append((c, h, (n, h), None))
            elif n in repo.dirs and a.startswith(n + "/") and h + 1 <= G6_MAX_HOPS:
                cands.append((c + repo.size(a), h + 1, (n, h), a))
        if not cands:
            det.append("%s %s: not reachable in <= %d hops (%d B)" % (q["id"], a, G6_MAX_HOPS, repo.size(a)))
            continue
        c, h, st, extra = min(cands)
        route = path_to(best, st) + ([extra] if extra else [])
        if c > G6_MAX_BYTES:
            det.append("%s %s: cheapest route %d B > %d B: %s" % (q["id"], a, c, G6_MAX_BYTES, " -> ".join(route)))
            continue
        passed += 1
        info.append("%s ok: %d hops, %.1f KB: %s" % (q["id"], h, c / 1024, " -> ".join(route)))
    return result("G6", passed == len(qs), "%d/%d questions answerable within %d hops and %d KB"
                  % (passed, len(qs), G6_MAX_HOPS, G6_MAX_BYTES // 1024), det, info)


def gate_g7(repo, opts):
    p = "docs/index.html"
    t = repo.text(p) if p in repo.fileset else None
    manual = ["G7 'regenerated from the same sources as the front doors' cannot be checked mechanically: "
              "a maintainer compares docs/index.html with README.md / CHALLENGES.md / LEDGER.json by hand "
              "(or a generator script lands and this gate starts running it)."]
    if t is None:
        return result("G7", False, "docs/index.html missing", manual=manual)
    dead = [(l, r) for l, r, _k, _t, tgt in repo.links().get(p, []) if tgt is None]
    vp = bool(re.search(r"<meta[^>]+name\s*=\s*[\"']viewport[\"']", t, re.I))
    dark = bool(re.search(r"prefers-color-scheme\s*:\s*dark", t, re.I))
    det = ["dead link line %d: %s" % x for x in dead]
    if not vp:
        det.append("no <meta name=\"viewport\"> (phone width)")
    if not dark:
        det.append("no prefers-color-scheme: dark rule")
    return result("G7", not dead and vp and dark, "%d dead links, viewport %s, dark mode %s"
                  % (len(dead), "yes" if vp else "NO", "yes" if dark else "NO"), det, manual=manual)


GATES = {"G0": gate_g0, "G1": gate_g1, "G2": gate_g2, "G3": gate_g3, "G4": gate_g4, "G5": gate_g5,
         "G6": gate_g6, "G7": gate_g7}


# ------------------------------------------------------------------------------------------------
# baseline
# ------------------------------------------------------------------------------------------------
def baseline(repo):
    md = [f for f in repo.files if f.endswith(".md")]
    st = link_stats(repo)
    dist = repo.bfs(["README.md"])
    md_reached = sum(1 for f in md if repo.eff_dist(dist, f) is not None)
    md_reached_direct = sum(1 for f in md if f in dist)
    A = "liber-primus/analysis"
    loose = [f for f in repo.files if f.startswith(A + "/") and "/" not in f[len(A) + 1:]]
    docs = where_docs(repo)
    pickups = [f for f in docs if os.path.basename(f).upper().startswith("PICKUP")]
    live = [f for f in docs if not doc_is_historical(repo, f)]
    truth, ch, stale, okc, exempt = g3_claims(repo)
    named = [f for f in repo.files if re.match(r"(?i)^(README|PICKUP|SYNTHESIS)", os.path.basename(f))]
    rows = [
        ("tracked files / markdown files", "%d / %d" % (len(repo.files), len(md))),
        ("relative markdown links that point nowhere", "%d of %d" % (st["rel_md_dead"], st["rel_md_total"])),
        ("all repo links (relative + github.com/Dukotah/cicada3301 URLs, md + llms.txt + docs/index.html) dead",
         "%d of %d" % (st["dead"], st["total"])),
        ("markdown files reachable from README.md by following links",
         "%d of %d (%d by link alone, rest via a linked directory)" % (md_reached, len(md), md_reached_direct)),
        ("loose files at the root of liber-primus/analysis/", "%d (%d .py)" % (len(loose), sum(f.endswith(".py") for f in loose))),
        ("'where we are' documents (PICKUP-HERE*, non-round SYNTHESIS*)",
         "%d (%d PICKUP-HERE); live, unbannered: %s" % (len(docs), len(pickups), ", ".join(live) or "none")),
        ("stale front-door numbers (G3 probes)", "%d (%d historical claims correctly ignored)" % (len(stale), len(exempt))),
        ("files named README / PICKUP / SYNTHESIS", str(len(named))),
        ("sources: challenges / crossed / struck / ledger rows / latest round",
         "%d / %d / %d / %s / %d" % (truth["count"], truth["crossed"], len(ch["struck"]), truth["ledger"], truth["round"])),
    ]
    return rows, stale


# ------------------------------------------------------------------------------------------------
# self-test fixture
# ------------------------------------------------------------------------------------------------
def _w(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)


def build_fixture(root):
    """A tiny repo that passes every gate."""
    ok_script = "import sys\nprint('ok')\nsys.exit(0)\n"
    _w(root, "liber-primus/tests/validate.py", ok_script)
    _w(root, "liber-primus/analysis/handoff/check_consistency.py", ok_script)
    _w(root, "liber-primus/analysis/handoff/validate_ledger.py", ok_script)
    _w(root, "liber-primus/analysis/handoff/README.md", "# handoff\nTools. Row A-01.\n")
    _w(root, "liber-primus/analysis/round1/README.md", "# Round 1\nLane L1, ledger row A-01. [results](L1/RESULTS.md)\n")
    _w(root, "liber-primus/analysis/round1/L1/RESULTS.md", "# R1 L1\nNegative.\n")
    _w(root, "liber-primus/analysis/round1/L1/run.py", "print(1)\n")
    _w(root, "liber-primus/analysis/round2/README.md", "# Round 2\nLane L1, ledger row A-02. [synthesis](SYNTHESIS.md)\n")
    _w(root, "liber-primus/analysis/round2/SYNTHESIS.md", "# Round 2 synthesis\nThe doublet filter suppresses repeats.\n")
    _w(root, "liber-primus/analysis/README.md",
       "# analysis\n- [round1](round1/)\n- [round2](round2/README.md)\n- [handoff](handoff/)\n")
    _w(root, "liber-primus/LEDGER.json", json.dumps({"counts": {"total": 2}, "entries": [
        {"id": "A-01", "round": "1", "lane": "L1", "status": "negative",
         "evidence": ["RESULTS.md", "liber-primus/analysis/round1/L1/run.py"],
         "reproduce": "cd liber-primus/analysis/round1/L1 && python3 run.py --json out.json"},
        {"id": "A-02", "round": "2", "lane": None, "status": "measured",
         "evidence": ["liber-primus/analysis/round2/SYNTHESIS.md", "liber-primus/data/big.npz"],
         "reproduce": None}]}, indent=1))
    _w(root, ".gitignore", "*.npz\n")
    _w(root, "liber-primus/PICKUP-HERE.md",
       "# PICKUP-HERE\nCurrent through Round 2. Older: [the root one](../PICKUP-HERE.md).\n")
    _w(root, "PICKUP-HERE.md", "# PICKUP-HERE (old)\n> SUPERSEDED: frozen at Round 1. Live: "
                               "[liber-primus/PICKUP-HERE.md](liber-primus/PICKUP-HERE.md)\n")
    _w(root, "CHALLENGES.md",
       "# Challenges\n\nThree problems you can start today (C1 already crossed, C3 is struck).\n\n"
       "## At a glance\n\n| | challenge | for | effort | checker | finish line | current best |\n"
       "|---|---|---|---|---|---|---|\n"
       "| **C0** | Decode | anyone | unbounded | `liber-primus/analysis/round1/L1/run.py` | oracle | unsolved |\n"
       "| **C1** | Easy one — **CROSSED by someone** | all | 1h | `challenges/c1.py` | 1/1 | 1/1 |\n"
       "| **C2** | Medium | all | days | `challenges/c2.py` | 2/2 | 0/2 |\n"
       "| ~~C3~~ | Broken one *(retired)* | — | — | `challenges/c2.py` | none | — |\n\n"
       "## C1\nThe page-numbering offset is book page number minus one.\n")
    _w(root, "challenges/c1.py", "print(1)\n")
    _w(root, "challenges/c2.py", "print(2)\n")
    _w(root, "AGENTS.md", "# AGENTS\nThree open challenges (C0-C3) in [CHALLENGES.md](CHALLENGES.md). "
                          "Round 3 in progress. ~~Round 1 in progress~~ (struck, must be ignored).\n\n"
                          "_2026-01-01_: old log entry, Round 1 in progress (dated, must be ignored).\n\n"
                          "## Historical (superseded) notes\nWe had 1 ledger rows then.\n")
    _w(root, "CONTRIBUTING.md", "# Contributing\nSee [AGENTS.md](AGENTS.md).\n")
    _w(root, "llms.txt", "# fixture\n- [AGENTS.md](https://github.com/Dukotah/cicada3301/blob/master/AGENTS.md)\n"
                         "- [ledger](liber-primus/LEDGER.json): 2 ledger rows\n")
    _w(root, "docs/index.html", "<!doctype html><html><head><meta name=\"viewport\" content=\"width=device-width\">"
                                "<style>@media (prefers-color-scheme: dark){body{background:#000}}</style></head>"
                                "<body><a href=\"https://github.com/Dukotah/cicada3301/blob/master/CHALLENGES.md\">c</a>"
                                "<a href=\"../README.md\">r</a></body></html>\n")
    _w(root, "README.md",
       "# Fixture\n\nLEDGER.json: 2 rows. [Agents](AGENTS.md) · [Challenges](CHALLENGES.md) · "
       "[Contributing](CONTRIBUTING.md) · [llms](llms.txt) · [site](docs/index.html) · "
       "[pickup](liber-primus/PICKUP-HERE.md) · [analysis](liber-primus/analysis/README.md) · "
       "[ledger](liber-primus/LEDGER.json) · [checkers](challenges/)\n")
    q = [("What is the page offset?", "CHALLENGES.md", "book page number minus one"),
         ("What does the doublet filter do?", "liber-primus/analysis/round2/SYNTHESIS.md", "suppresses repeats")]
    qs = [{"id": "Q%02d" % (i + 1), "question": a, "anchor": b, "answer_words": len(norm_answer(c).split()),
           "answer_sha256": hashlib.sha256(norm_answer(c).encode()).hexdigest()} for i, (a, b, c) in enumerate(q)]
    _w(root, QUESTIONS_REL, json.dumps({"questions": qs}, indent=1))


def _append(root, rel, text):
    with open(os.path.join(root, rel), "a", encoding="utf-8") as f:
        f.write(text)


def _replace(root, rel, old, new):
    p = os.path.join(root, rel)
    t = open(p, encoding="utf-8").read()
    assert old in t, (rel, old)
    open(p, "w", encoding="utf-8").write(t.replace(old, new))


DEFECTS = {
    "G0": ("ledger cites a file that does not exist",
           lambda r: _replace(r, "liber-primus/LEDGER.json", "\"RESULTS.md\"", "\"RESULTS-gone.md\"")),
    "G1": ("dead relative link in README.md",
           lambda r: _append(r, "README.md", "\nSee [the plan](docs/PLAN.md).\n")),
    "G2": ("round folder nobody links to",
           lambda r: _w(r, "liber-primus/analysis/round3/README.md", "# Round 3\nRow A-03.\n")),
    "G3": ("AGENTS.md says 'Round 1 in progress' unmarked",
           lambda r: _replace(r, "AGENTS.md", "Round 3 in progress.", "Round 3 in progress. As of 2026-02-02 (Round 1 in progress).")),
    "G4": ("a second unbannered, unlinked PICKUP-HERE",
           lambda r: _w(r, "liber-primus/analysis/PICKUP-HERE-old.md", "# Pickup\nWhere we are: Round 1.\n")),
    "G5": ("a loose script at liber-primus/analysis/",
           lambda r: _w(r, "liber-primus/analysis/lane_x.py", "print('x')\n")),
    "G6": ("an answer pushed 4 hops deep",
           lambda r: (_w(r, "liber-primus/analysis/round2/deep/a.md", "[b](b.md)\n"),
                      _w(r, "liber-primus/analysis/round2/deep/b.md", "The doublet filter suppresses repeats.\n"),
                      _replace(r, "liber-primus/analysis/round2/SYNTHESIS.md", "The doublet filter suppresses repeats.",
                               "Moved: [deep](deep/a.md)."),
                      _replace(r, QUESTIONS_REL, "liber-primus/analysis/round2/SYNTHESIS.md",
                               "liber-primus/analysis/round2/deep/b.md"))),
    "G7": ("docs/index.html loses its viewport meta",
           lambda r: _replace(r, "docs/index.html", "<meta name=\"viewport\" content=\"width=device-width\">", "")),
}


def run_gates(repo, gates, opts):
    return [GATES[g](repo, opts) for g in gates]


def self_test(as_json=False):
    rows, allgood = [], True
    tmp = tempfile.mkdtemp(prefix="c27_fixture_")
    try:
        clean = os.path.join(tmp, "clean")
        build_fixture(clean)
        opts = {"questions": os.path.join(clean, QUESTIONS_REL)}
        base = {r["gate"]: r for r in run_gates(Repo(clean), list(GATES), opts)}
        for g in GATES:
            if not base[g]["pass"]:
                allgood = False
            rows.append({"case": "clean", "gate": g, "pass": base[g]["pass"], "summary": base[g]["summary"],
                         "details": base[g]["details"]})
        # MOVED.json: move a ledger-cited, linked file; record it; every gate must stay green
        mv = os.path.join(tmp, "moved")
        build_fixture(mv)
        os.makedirs(os.path.join(mv, "liber-primus/analysis/round1/L1-renamed"), exist_ok=True)
        os.rename(os.path.join(mv, "liber-primus/analysis/round1/L1/RESULTS.md"),
                  os.path.join(mv, "liber-primus/analysis/round1/L1-renamed/RESULTS.md"))
        _w(mv, "MOVED.json", json.dumps({"liber-primus/analysis/round1/L1/RESULTS.md":
                                         "liber-primus/analysis/round1/L1-renamed/RESULTS.md"}))
        rm = run_gates(Repo(mv), list(GATES), {"questions": os.path.join(mv, QUESTIONS_REL)})
        mv_ok = all(r["pass"] for r in rm)
        allgood &= mv_ok
        rows.append({"case": "moved file + MOVED.json", "gate": "all", "pass": mv_ok,
                     "summary": "all gates green" if mv_ok else "; ".join("%s: %s" % (r["gate"], r["details"][:2]) for r in rm if not r["pass"])})
        # one planted defect per gate: that gate fails
        for g, (desc, plant) in DEFECTS.items():
            d = os.path.join(tmp, "defect_" + g)
            build_fixture(d)
            plant(d)
            r = GATES[g](Repo(d), {"questions": os.path.join(d, QUESTIONS_REL)})
            caught = not r["pass"]
            allgood &= caught
            rows.append({"case": "planted: " + desc, "gate": g, "pass": r["pass"], "caught": caught,
                         "summary": r["summary"], "details": r["details"][:3]})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if as_json:
        print(json.dumps({"self_test": "PASS" if allgood else "FAIL", "cases": rows}, indent=2))
    else:
        print("C27 self-test (synthetic fixture in a temp dir)\n")
        for r in rows:
            if r["case"].startswith("planted"):
                mark = "CAUGHT" if r["caught"] else "MISSED"
            else:
                mark = "PASS" if r["pass"] else "FAIL"
            print("  [%-6s] %-4s %-55s %s" % (mark, r["gate"], r["case"][:55], r["summary"]))
            if mark in ("FAIL", "MISSED"):
                for x in r.get("details", []):
                    print("           %s" % x)
        print("\nSELF-TEST: %s" % ("PASS" if allgood else "FAIL"))
    return allgood


# ------------------------------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--gate", action="append", help="G0..G7 (repeatable); default all")
    ap.add_argument("--fast", action="store_true", help="G0: skip the three subprocess scripts")
    ap.add_argument("--baseline", action="store_true", help="print the measured first-pass table")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--base", help="G0: git rev to check deletions against (rule 1)")
    ap.add_argument("--root", default=ROOT, help=argparse.SUPPRESS)
    ap.add_argument("-v", "--verbose", action="store_true", help="print info lines and all details")
    a = ap.parse_args(argv)
    if a.self_test:
        return 0 if self_test(a.json) else 1
    repo = Repo(a.root)
    if a.baseline:
        rows, stale = baseline(repo)
        if a.json:
            print(json.dumps({"baseline": [{"measure": m, "now": v} for m, v in rows], "stale_claims": stale}, indent=2))
        else:
            print("C27 baseline (live, %s)\n\n| measure | now |\n|---|---|" % time.strftime("%Y-%m-%d"))
            for m, v in rows:
                print("| %s | %s |" % (m, v))
        return 0
    gates = [g.upper() for g in (a.gate or list(GATES))]
    for g in gates:
        if g not in GATES:
            ap.error("unknown gate %s" % g)
    res = run_gates(repo, gates, {"fast": a.fast, "base": a.base})
    allp = all(r["pass"] for r in res)
    if a.json:
        print(json.dumps({"pass": allp, "gates": res}, indent=2, default=str))
    else:
        print("C27 One door: repo-shape gates\n")
        for r in res:
            print("[%s] %s  %s" % ("PASS" if r["pass"] else "FAIL", r["gate"], r["summary"]))
            dl = r["details"] if a.verbose else r["details"][:12]
            for d in dl:
                print("       - %s" % d)
            if not a.verbose and len(r["details"]) > 12:
                print("       ... %d more (-v)" % (len(r["details"]) - 12))
            for i in (r["info"] if a.verbose else r["info"][:4]):
                print("       . %s" % i)
            for m in r["manual"]:
                print("       ? MANUAL: %s" % m)
        print("\n%d/%d gates pass%s" % (sum(r["pass"] for r in res), len(res), "" if allp else " (exit 1)"))
    return 0 if allp else 1


if __name__ == "__main__":
    sys.exit(main())
