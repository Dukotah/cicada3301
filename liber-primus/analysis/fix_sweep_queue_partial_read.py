"""Patch sweep_queue.py: the crash that stopped the deletion sweep was a partial read of a live checkpoint.

The sweep writes analysis/gl_vdelete.json in place after every chunk; the queue's watchdog reads the same file every
thirty seconds.  A read that lands mid-write is a truncated JSON, json.load raises, and the whole queue dies - which is
exactly what happened at 571 940 864 seeds.  Two changes: the loader retries instead of raising, and a queue that cannot
read an existing checkpoint refuses to restart the epoch from zero.
"""
import ast
import sys

PATH = "analysis/sweep_queue.py"
src = open(PATH, encoding="utf-8").read()

OLD_LOAD = '''def load(path):
    p = os.path.join(LP, path)
    if not os.path.exists(p):
        return None
    return json.load(open(p, encoding="utf-8"))'''

NEW_LOAD = '''def load(path, tries=6, pause=0.25):
    """read a checkpoint that another process may be writing: a partial file is retried, never fatal

    The sweep rewrites its checkpoint in place after every chunk while this queue polls it, so a truncation is a normal
    race rather than corruption.  On the sixth failure the caller gets None, which the watchdog reads as "unchanged" and
    run_family reads as "do not restart this epoch from zero".
    """
    p = os.path.join(LP, path)
    if not os.path.exists(p):
        return None
    last = None
    for _ in range(tries):
        try:
            return json.load(open(p, encoding="utf-8"))
        except (ValueError, OSError) as exc:
            last = exc
            time.sleep(pause)
    print("[queue] %s unreadable after %d tries (%s)" % (path, tries, last), flush=True)
    return None'''

OLD_GUARD = '''def run_family(family, lo, hi, ckpt, log, stall=900, max_restarts=40):
    st = sanitize(ckpt, lo)'''
NEW_GUARD = '''def run_family(family, lo, hi, ckpt, log, stall=900, max_restarts=40):
    st = sanitize(ckpt, lo)
    if st is None and os.path.exists(os.path.join(LP, ckpt)):
        print("[queue] %s checkpoint unreadable - refusing to restart the epoch from zero" % family, flush=True)
        return 4'''

OLD_LOOP = '''        cur = load(ckpt) or {}
            if cur.get("next", last_next) != last_next:'''
if OLD_LOOP not in src:
    OLD_LOOP = '''            cur = load(ckpt) or {}
            if cur.get("next", last_next) != last_next:'''
NEW_LOOP = '''            cur = load(ckpt) or {}
            if cur.get("next", last_next) != last_next:'''

for old, new in ((OLD_LOAD, NEW_LOAD), (OLD_GUARD, NEW_GUARD)):
    if old not in src:
        raise SystemExit("pattern not found:\n%s" % old[:120])
    src = src.replace(old, new, 1)

ast.parse(src)
open(PATH, "w", encoding="utf-8").write(src)
print("patched", PATH)
