"""Build challenges/c24/vectors.json from the REAL runtimes (not from our ports).

    python challenges/c24/make_vectors.py              # needs gcc, javac/java, and docker (python:2.7, ubuntu:12.04)
    python challenges/c24/make_vectors.py --no-docker  # host gcc + host JDK only (Python 2.7 / glibc 2.15 skipped)

What runs where (recorded in vectors.json["runtimes"]):
  * Java    host javac/java (java.util.Random's algorithm is fixed by the JLS since 1.0; nextInt(bound) since 1.2),
            and an OpenJDK 7 image (azul/zulu-openjdk:7) if it can be pulled.
  * glibc   host gcc + host glibc, and gcc inside ubuntu:12.04 (glibc 2.15) via old-releases.ubuntu.com.
  * Python  python:2.7 image (2.7.18; the MT19937 core, seed(), random() and choice() are unchanged in 2.7.x).
Every runtime prints the same JSON shape; a case is kept only if every runtime that ran it agrees, and the
disagreement (if any) is printed and recorded. The ports in generators.py are NOT used to make the vectors;
c24_prng_state.py --self-test compares the ports against them.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import generators as G  # noqa: E402  (only for building the rejection-loop seed and the explicit-state words)

NOUT = 400
JDK7_IMAGE = "azul/zulu-openjdk:7"   # an OpenJDK 7 build; the official openjdk:7 tag is gone from Docker Hub


def det_words(n, seed):
    """Deterministic 'random' 32-bit words for explicit-state cases (splitmix64, independent of every port)."""
    out, x = [], seed & ((1 << 64) - 1)
    for _ in range(n):
        x = (x + 0x9E3779B97F4A7C15) & ((1 << 64) - 1)
        z = x
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & ((1 << 64) - 1)
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & ((1 << 64) - 1)
        out.append((z ^ (z >> 31)) & 0xFFFFFFFF)
    return out


# ---------------------------------------------------------------- cases
def rejection_seed():
    """A Java constructor seed whose FIRST next(31) is 2^31 - 1 (>= 2^31 - 8, so nextInt(29) must reject once)."""
    s1 = ((1 << 31) - 1) << 17 | 0x1234
    s0 = G.java_step_back(s1, 1)
    return s0 ^ G.J_MULT


JAVA_CASES = [{"seed": s, "discard": d} for s, d in
              [(0, 0), (1, 0), (42, 0), (-1, 0), (3301, 1000), ((1 << 40) + 12345, 0), (-(1 << 62) + 7, 0)]]
JAVA_CASES.append({"seed": rejection_seed(), "discard": 0, "note": "first next(31) = 2^31-1: rejection loop"})

GLIBC_CASES = [{"seed": s, "discard": d} for s, d in
               [(1, 0), (0, 0), (3301, 0), ((1 << 31) + 5, 0), (0xFFFFFFFF, 0), (12345, 100000)]]
GLIBC_CASES += [{"words31": det_words(31, k), "discard": d} for k, d in [(1, 0), (2, 0), (3, 1 << 20)]]

PY_CASES = [{"seed": s, "discard": d} for s, d in [(0, 0), (1, 0), (3301, 0), ((1 << 80) + 7, 0), (12345, 5000)]]
PY_CASES += [{"mt": det_words(624, 100 + k), "pos": p, "discard": 0} for k, p in [(0, 624), (1, 0), (2, 313)]]


# ---------------------------------------------------------------- sources
JAVA_SRC = r"""
import java.util.Random;
public class V {
  public static void main(String[] a) {
    long seed = Long.parseLong(a[0]); int n = Integer.parseInt(a[1]); int d = Integer.parseInt(a[2]);
    Random r = new Random(seed);
    for (int i = 0; i < d; i++) r.nextInt(29);
    StringBuilder sb = new StringBuilder();
    for (int i = 0; i < n; i++) { if (i > 0) sb.append(','); sb.append(r.nextInt(29)); }
    System.out.println(sb);
  }
}
"""

C_SRC = r"""
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
static char buf[128];
int main(int argc, char **argv) {
  /* argv: mode(seed|words) seed_or_0 n discard [31 words] */
  int n = atoi(argv[3]); long d = atol(argv[4]);
  unsigned int seed = (unsigned int) strtoul(argv[2], 0, 10);
  initstate(seed, buf, 128);
  if (strcmp(argv[1], "words") == 0) {
    int32_t *st = (int32_t *) buf + 1;
    for (int i = 0; i < 31; i++) st[i] = (int32_t) (uint32_t) strtoul(argv[5 + i], 0, 10);
    setstate(buf);
  }
  for (long i = 0; i < d; i++) random();
  for (int i = 0; i < n; i++) { long v = random(); printf(i ? ",%ld" : "%ld", v); }
  printf("\n");
  return 0;
}
"""

PY2_SRC = r"""
import json, random, sys
cases = json.load(open(sys.argv[1]))
out = []
for c in cases:
    r = random.Random()
    if 'seed' in c:
        r.seed(c['seed'])
    else:
        r.setstate((3, tuple([long(w) for w in c['mt']] + [c['pos']]), None))
    for _ in range(c['discard']):
        r.random()
    s = r.getstate()[1]
    ch = [r.choice(range(29)) for _ in range(%d)]
    r2 = random.Random(); r2.setstate((3, s, None))
    fl = [repr(r2.random()) for _ in range(8)]
    out.append({'choice': ch, 'random_repr': fl})
import platform
print(json.dumps({'version': platform.python_version(), 'out': out}))
""" % NOUT


def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw).stdout


def docker():
    return ["sudo", "-n", "docker"] if subprocess.run(["docker", "info"], capture_output=True).returncode else ["docker"]


# ---------------------------------------------------------------- runners
def run_java_host(tmp):
    open(os.path.join(tmp, "V.java"), "w").write(JAVA_SRC)
    sh(["javac", "--release", "8", "V.java"], cwd=tmp)
    ver = subprocess.run(["java", "-version"], capture_output=True, text=True).stderr.splitlines()[0]
    outs = [[int(x) for x in sh(["java", "-cp", tmp, "V", str(c["seed"]), str(NOUT), str(c["discard"])]).split(",")]
            for c in JAVA_CASES]
    return ver, outs


def run_java_docker(tmp):
    dk = docker()
    ver = subprocess.run(dk + ["run", "--rm", JDK7_IMAGE, "java", "-version"], capture_output=True, text=True)
    if ver.returncode:
        raise RuntimeError(ver.stderr[-300:])
    ver = ver.stderr.splitlines()[0]
    script = "javac V.java && " + " && ".join(
        f"java V {c['seed']} {NOUT} {c['discard']}" for c in JAVA_CASES)
    out = sh(dk + ["run", "--rm", "-v", f"{tmp}:/w", "-w", "/w", JDK7_IMAGE, "sh", "-c", script]).split()
    return ver, [[int(x) for x in line.split(",")] for line in out]


def c_args(c):
    if "words31" in c:
        return ["words", "1", str(NOUT), str(c["discard"])] + [str(w) for w in c["words31"]]
    return ["seed", str(c["seed"] & 0xFFFFFFFF), str(NOUT), str(c["discard"])]


def run_c_host(tmp):
    open(os.path.join(tmp, "g.c"), "w").write(C_SRC)
    sh(["gcc", "-O1", "-o", os.path.join(tmp, "g"), os.path.join(tmp, "g.c")])
    ver = sh(["ldd", "--version"]).splitlines()[0]
    return ver, [[int(x) for x in sh([os.path.join(tmp, "g")] + c_args(c)).split(",")] for c in GLIBC_CASES]


def run_c_docker(tmp):
    dk = docker()
    lines = [" ".join(["./g"] + c_args(c)) for c in GLIBC_CASES]
    script = ("sed -i 's#http://[a-z.]*ubuntu.com#http://old-releases.ubuntu.com#' /etc/apt/sources.list && "
              "apt-get update -qq >/dev/null 2>&1 && apt-get install -y -qq gcc libc6-dev >/dev/null 2>&1 && "
              "gcc -std=c99 -O1 -o g g.c && ldd --version | head -1 && " + " && ".join(lines))
    out = sh(dk + ["run", "--rm", "-v", f"{tmp}:/w", "-w", "/w", "ubuntu:12.04", "sh", "-c", script],
             timeout=900).strip().splitlines()
    return out[0], [[int(x) for x in line.split(",")] for line in out[1:]]


def run_py27_docker(tmp):
    dk = docker()
    open(os.path.join(tmp, "v.py"), "w").write(PY2_SRC)
    json.dump(PY_CASES, open(os.path.join(tmp, "cases.json"), "w"))
    res = json.loads(sh(dk + ["run", "--rm", "-v", f"{tmp}:/w", "-w", "/w", "python:2.7", "python", "v.py",
                              "cases.json"]))
    return "Python " + res["version"] + " (docker python:2.7)", res["out"]


def agree(name, results):
    """results: {runtime: outs}. Returns the common outs; raises on any disagreement."""
    names = list(results)
    base = results[names[0]]
    for nm in names[1:]:
        for i, (a, b) in enumerate(zip(base, results[nm])):
            if a != b:
                raise SystemExit(f"{name}: case {i} DISAGREES between {names[0]} and {nm}")
    return base


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-docker", action="store_true")
    ap.add_argument("--out", default=os.path.join(HERE, "vectors.json"))
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix="c24vec_")
    os.chmod(tmp, 0o777)
    runtimes, notes = {}, []
    try:
        jres = {}
        v, o = run_java_host(tmp)
        jres[v] = o
        if not a.no_docker:
            try:
                v, o = run_java_docker(tmp)
                jres[v + " (docker " + JDK7_IMAGE + ")"] = o
            except Exception as e:  # noqa: BLE001
                notes.append(f"JDK 7 image not run: {str(e)[:200]}")
        java_out = agree("java", jres)
        runtimes["java"] = list(jres)

        gres = {}
        v, o = run_c_host(tmp)
        gres[v + " (host gcc)"] = o
        if not a.no_docker:
            try:
                v, o = run_c_docker(tmp)
                gres[v + " (docker ubuntu:12.04)"] = o
            except Exception as e:  # noqa: BLE001
                notes.append(f"ubuntu:12.04 glibc not run: {str(e)[:200]}")
        glibc_out = agree("glibc", gres)
        runtimes["glibc"] = list(gres)

        py_out = None
        if not a.no_docker:
            v, py_out = run_py27_docker(tmp)
            runtimes["python2.7"] = [v]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    vec = {
        "about": "Outputs of the REAL runtimes, made by challenges/c24/make_vectors.py. Java: new Random(seed), "
                 "`discard` calls of nextInt(29) thrown away, then nextInt(29) x n. glibc: initstate(seed, buf, 128) "
                 "(or, for words31 cases, initstate(1, buf, 128), the 31 state words overwritten, setstate(buf)), "
                 "`discard` calls of random() thrown away, then random() x n (raw 31-bit values; % 29 is the "
                 "keystream). Python 2.7: Random().seed(seed) or setstate((3, tuple(mt + [pos]), None)), `discard` "
                 "calls of random(), then choice(range(29)) x n; random_repr = repr() of the first 8 random() "
                 "values from the same point.",
        "n": NOUT,
        "runtimes": runtimes,
        "notes": notes,
        "java": [dict(c, nextInt29=o) for c, o in zip(JAVA_CASES, java_out)],
        "glibc": [dict(c, random=o) for c, o in zip(GLIBC_CASES, glibc_out)],
    }
    if py_out is not None:
        vec["python2.7"] = [dict(c, **o) for c, o in zip(PY_CASES, py_out)]
    json.dump(vec, open(a.out, "w"), separators=(",", ":"))
    print("runtimes:", json.dumps(runtimes, indent=1))
    for n in notes:
        print("note:", n)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
