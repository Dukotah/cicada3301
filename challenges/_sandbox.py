"""Run a challenge submission in a separate, isolated Python process (R47-H2; fixes R47-X1 §3.4).

The heavy-lift checkers (C8, C9, C10) used to import your file into their own process, and C2 and C3
did so until 2026-12-01, so a submission could
walk up the stack and read the plaintext, the plant key or the checker's own lists (R47-X1 did exactly that and
"passed" all three). Now:

  * the checker builds and scores every plant in ITS process;
  * your file is loaded by this module's runner in a CHILD process started as `python -I` (isolated mode: no
    PYTHON* environment variables, no user site-packages, no script directory on sys.path) with a minimal
    environment and the repo root as working directory;
  * the child receives, one call at a time over a pipe, only the arguments the challenge says you get
    (C8: a rune window; C9: C and K; C10: C and the printed lengths), never the plaintext, a key you are not
    owed, the seed or the checker's objects, and it returns only a number or a list of rune indices;
  * calls arrive in a random order drawn from os.urandom (independent of --seed), so "the first n calls are
    the positives" is not information a submission has.

What this does NOT stop: a deliberately hostile program running as your own user can still inspect other
processes (the parent's command line, its memory). That is not a gap in the checker's logic but in the
operating system's, and it is why every crossing is also code-reviewed before credit (CHALLENGES.md, How
sealing works). Your file may import the repo's public code (_heavy, skipdecode, lp, ...): sys.path in the
child holds challenges/ and the liber-primus source folders, as `import _common` sets them.
"""
import json
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
_ENV_KEEP = ("SYSTEMROOT", "SystemRoot", "PATH", "TEMP", "TMP", "WINDIR", "COMSPEC", "PATHEXT",
             "LANG", "LC_ALL", "HOME", "USERPROFILE", "NUMBER_OF_PROCESSORS")


class SubmissionError(RuntimeError):
    """The submission crashed, returned the wrong type, or the child died. Not a TypeError on purpose:
    benchmark/gates.run_all() swallows TypeError and silently falls back to the reference decoder."""


class SubmissionTimeout(SubmissionError):
    pass


class Sandbox:
    """sb = Sandbox(path, func, kind, attrs=("REGISTER",), timeout=None); sb.call(*args); sb.map(arg_tuples)

    kind: "float" (C8 score), "plain" (C9 decode: dict with plain_idx, or a list), "list" (C10 attack)
    or "preimage" (C13: either {"plain_idx": [...]} or {"alt_plain": [...], "alt_shift": [...]}),
    or "c19" (C19: a list of {"plain_idx": [...], "score": float}, one per key),
    or "sections" (C21: a list of rune-index lists in, a list of rune-index lists or None out),
    or "decode3" (C3: {"score": float, "translit": str[, "plain_idx": [...]]}).
    timeout: wall-clock seconds per call; on expiry the child is killed and restarted (fresh state) and the
    call raises SubmissionTimeout.
    """

    def __init__(self, path, func, kind, attrs=(), timeout=None, allow_dir=None):
        self.path, self.func, self.kind, self.attrs_req, self.timeout = os.path.abspath(path), func, kind, attrs, timeout
        self.allow_dir = os.path.abspath(allow_dir) if allow_dir else None
        self.calls = 0
        self._start()

    def _start(self):
        import queue
        import threading
        env = {k: os.environ[k] for k in _ENV_KEEP if k in os.environ}
        env["PYTHONIOENCODING"] = "utf-8"
        if self.allow_dir:
            env["C21_ALLOW_DIR"] = self.allow_dir      # C21: install the file/network audit hook in the child
        self.p = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "_sandbox.py"), "--child",
                                   self.path, self.func, self.kind, ",".join(self.attrs_req)],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=ROOT, env=env,
                                  text=True, encoding="utf-8", bufsize=1)
        self.q = queue.Queue()
        p, q = self.p, self.q

        def pump():
            for line in p.stdout:
                q.put(line)
            q.put(None)
        threading.Thread(target=pump, daemon=True).start()
        hello = self._read(timeout=120)
        if "e" in hello:
            self.close()
            raise SubmissionError(f"could not load {self.path}: {hello['e']}")
        self.attrs = hello.get("attrs", {})

    def _read(self, timeout=None):
        import queue
        try:
            line = self.q.get(timeout=timeout)
        except queue.Empty:
            self.p.kill()
            self._start()
            raise SubmissionTimeout(f"call exceeded {timeout} s; submission process restarted")
        if not line:
            raise SubmissionError(f"submission process exited (code {self.p.poll()})")
        return json.loads(line)

    def call(self, *args):
        self.p.stdin.write(json.dumps({"a": args}) + "\n")
        self.p.stdin.flush()
        self.calls += 1
        r = self._read(timeout=self.timeout)
        if "e" in r:
            raise SubmissionError(r["e"])
        return r["r"]

    def map(self, arg_tuples, on_error=None):
        """Call once per argument tuple, in a random order (os.urandom), results returned in input order.
        With on_error=callable(i, exc) a failed call yields its return value instead of raising."""
        order = list(range(len(arg_tuples)))
        random.SystemRandom().shuffle(order)
        out = [None] * len(arg_tuples)
        for i in order:
            try:
                out[i] = self.call(*arg_tuples[i])
            except SubmissionError as e:
                if on_error is None:
                    raise
                out[i] = on_error(i, e)
                if self.p.poll() is not None:
                    self._start()
        return out

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=10)
        except Exception:
            self.p.kill()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


# ------------------------------------------------------------------ child side
def _coerce(kind, v):
    if kind == "float":
        x = float(v)
        if x != x:
            raise ValueError("score returned NaN")
        return x
    if kind == "plain" and isinstance(v, dict):
        v = v["plain_idx"]
    if kind == "preimage" and isinstance(v, dict) and "plain_idx" in v:
        return {"plain_idx": [int(x) for x in v["plain_idx"]]}
    if kind == "c19":
        # C19: a list with one {"plain_idx": [...], "score": float} per key
        if not isinstance(v, list):
            raise ValueError('return a list of {"plain_idx": [...], "score": float}, one per key')
        out = []
        for e in v:
            if not isinstance(e, dict) or "plain_idx" not in e or "score" not in e:
                raise ValueError('each entry must be {"plain_idx": [...], "score": float}')
            pi = [int(x) for x in e["plain_idx"]]
            if any(not 0 <= x < 29 for x in pi):
                raise ValueError("rune indices must be 0-28")
            sc = float(e["score"])
            if sc != sc:
                raise ValueError("score returned NaN")
            out.append({"plain_idx": pi, "score": sc})
        return out
    if kind == "sections":
        if not isinstance(v, (list, tuple)):
            raise ValueError("return a list with one entry (list of rune indices, or None) per section")
        out = []
        for e in v:
            if e is None:
                out.append(None)
                continue
            e = [int(x) for x in e]
            if any(not 0 <= x < 29 for x in e):
                raise ValueError("rune indices must be 0-28")
            out.append(e)
        return out
    if kind == "decode3":
        if not isinstance(v, dict) or "score" not in v or "translit" not in v:
            raise ValueError('return {"score": float, "translit": str[, "plain_idx": [...]]}')
        out = {"score": float(v["score"]), "translit": str(v["translit"])}
        if out["score"] != out["score"]:
            raise ValueError("score returned NaN")
        if "plain_idx" in v:
            out["plain_idx"] = [int(x) for x in v["plain_idx"]]
            if any(not 0 <= x < 29 for x in out["plain_idx"]):
                raise ValueError("rune indices must be 0-28")
        return out
    if kind == "preimage":
        if not isinstance(v, dict) or "alt_plain" not in v or "alt_shift" not in v:
            raise ValueError('return {"alt_plain": [...], "alt_shift": [...]} or {"plain_idx": [...]}')
        out = {k: [int(x) for x in v[k]] for k in ("alt_plain", "alt_shift")}
        if any(not 0 <= x < 29 for k in out for x in out[k]):
            raise ValueError("rune and shift values must be 0-28")
        return out
    out = [int(x) for x in v]
    if any(not 0 <= x < 29 for x in out):
        raise ValueError("rune indices must be 0-28")
    return out


def _install_audit_guard(allow_dir):
    """C21 only. Deny the submission any file read inside the repo except its own directory, and any network,
    subprocess or exec event (ctypes is import-banned by the checker scan; numpy itself needs it on Windows). Python's audit hook sees io.open_code too, so importing a repo module
    (lp, skipdecode, _common, ...) from the submission is refused as well. This is a guard, not a jail: code
    running as your user can still be hostile, which is why a crossing is also code-reviewed."""
    allow = os.path.normcase(os.path.realpath(allow_dir))
    root = os.path.normcase(os.path.realpath(ROOT))
    ok_prefix = tuple(os.path.normcase(os.path.realpath(p)) for p in {sys.prefix, sys.base_prefix, sys.exec_prefix})
    deny_events = ("socket.", "subprocess.", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.fork",
                   "os.remove", "os.rename", "os.rmdir", "os.mkdir", "shutil.", "webbrowser.")

    def hook(event, args):
        if event == "open":
            p = args[0]
            if isinstance(p, int) or p is None:
                return
            try:
                q = os.path.normcase(os.path.realpath(os.fsdecode(p)))
            except Exception:
                return
            if q.startswith(ok_prefix):
                return
            if (q == root or q.startswith(root + os.sep)) and not (q == allow or q.startswith(allow + os.sep)):
                raise PermissionError(f"C21 sandbox: {q} is outside the submission directory")
            return
        if event.startswith(deny_events):
            raise PermissionError(f"C21 sandbox: {event} is not allowed")
    sys.addaudithook(hook)


def _child(path, func, kind, attrs):
    real_out = os.fdopen(os.dup(1), "w", encoding="utf-8", newline="\n")
    os.dup2(2, 1)                              # anything the submission prints goes to stderr, not the pipe
    sys.stdout = sys.stderr
    sys.path.insert(0, HERE)
    import _common  # noqa: F401  (repo source folders on sys.path for the submission)
    import importlib.util

    def send(obj):
        real_out.write(json.dumps(obj) + "\n")
        real_out.flush()

    try:
        if os.environ.get("C21_ALLOW_DIR"):
            _install_audit_guard(os.environ["C21_ALLOW_DIR"])
        sys.path.insert(0, os.path.dirname(path))
        spec = importlib.util.spec_from_file_location("submission", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        fn = getattr(mod, func)
        got = {a: str(getattr(mod, a)) for a in attrs if a and hasattr(mod, a)}
    except BaseException as e:                 # noqa: BLE001
        send({"e": f"{type(e).__name__}: {e}"})
        return
    send({"attrs": got})
    for line in sys.stdin:
        try:
            args = json.loads(line)["a"]
            send({"r": _coerce(kind, fn(*args))})
        except BaseException as e:             # noqa: BLE001
            send({"e": f"{type(e).__name__}: {e}"})


if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "--child":
        _child(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5].split(",") if len(sys.argv) > 5 else [])
    else:
        print(__doc__)
