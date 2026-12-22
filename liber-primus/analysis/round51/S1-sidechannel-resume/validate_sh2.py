"""R51-S1: validate sh2.c 'apply' (forward shuffle) against independent references. Run INSIDE WSL (python3 + numpy):
   python3 validate_sh2.py   -> validate_sh2.json
 py3  : real CPython 3 random.Random(s).shuffle(list)
 np   : real numpy RandomState(s).shuffle(ndarray) and .shuffle(list)
 py27 : 2.7 algorithm j=int(random()*(i+1)) on CPython random() (identical int seeding / random() in 2.7 and 3.x)
 d48  : real perl List::Util::shuffle after srand(s)
 glibc: PHP 5 shuffle() reference (round50 shuffle_plant.shuf_php5, php_rand=random() via real glibc stream check)
 units: python per-unit reference for cont / reseed modes on sections.
"""
import json, os, random, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "round50", "L1-spacegen"))
from shuffle_plant import shuf_php5, shuf_perl, shuf_py27   # noqa (python refs from R50)

def apply(gen, seed, vals, units=None, mode="cont"):
    fn = os.path.join(HERE, "plant_tmp_val.txt")
    open(fn, "w").write("\n".join(map(str, vals)) + "\n")
    cmd = [os.path.join(HERE, "sh2"), "apply", gen, str(seed), fn] + ([units, mode] if units else [])
    return [int(x) for x in subprocess.run(cmd, capture_output=True, text=True).stdout.split()]

def py3_ref(x, s):
    x = list(x); random.Random(s).shuffle(x); return x
def np_ref(x, s):
    a = np.array(x); np.random.RandomState(s).shuffle(a); return a.tolist()
def np_ref_list(x, s):
    a = list(x); np.random.RandomState(s).shuffle(a); return a
def perl_ref(x, s):
    o = subprocess.run(["perl", "-MList::Util=shuffle", "-e", f"srand({s}); print join(',', shuffle(@ARGV))"] + [str(v) for v in x],
                       capture_output=True, text=True).stdout
    return [int(v) for v in o.split(",")]
REF = {"py3": py3_ref, "np": np_ref, "py27": shuf_py27, "d48": perl_ref, "glibc": shuf_php5}
SEEDS = [0, 1, 42, 3301, 1357924680, 4294967295]
res = {}
vals = list(range(2896))           # distinct values -> exact permutation comparison
for g, f in REF.items():
    for s in SEEDS:
        res[f"{g}_{s}"] = apply(g, s, vals) == f(vals, s)
for s in SEEDS[:3]:
    res[f"np_list_{s}"] = apply("np", s, vals) == np_ref_list(vals, s)
    res[f"d48_pyref_{s}"] = apply("d48", s, vals) == shuf_perl(vals, s)
# glibc stream check: python glibc_stream vs real glibc random() via refgen (php_rand = random())
import shuffle_plant as SP
ref = subprocess.run([os.path.join(HERE, "refgen"), "g", "3301", "50"], capture_output=True, text=True).stdout.split()
def php5_realglibc(x, s):
    st = [int(v) for v in subprocess.run([os.path.join(HERE, "refgen"), "g", str(s), str(len(x))], capture_output=True, text=True).stdout.split()]
    x = list(x); nl = len(x); k = 0
    while True:
        nl -= 1
        if nl == 0: break
        j = int((nl + 1.0) * (st[k] / 2147483648.0)); k += 1
        x[nl], x[j] = x[j], x[nl]
    return x
for s in SEEDS:
    res[f"glibc_vs_realglibc_stream_{s}"] = apply("glibc", s, vals) == php5_realglibc(vals, s)
res["note_glibc_4294967295"] = "R50 python ref glibc_stream does not wrap seed to int32; real glibc does (checked above)"
res["glibc_stream_vs_real_glibc"] = [int(v) for v in ref] == SP.glibc_stream(3301, 50)
# unit modes
us = [int(v) for v in open(os.path.join(HERE, "units_sect_join.txt")).read().split()] + [2896]
for g in ("py27", "py3", "np", "glibc", "d48"):
    for mode in ("cont", "reseed"):
        s = 3301
        out = []
        if mode == "reseed":
            for a, b in zip(us[:-1], us[1:]):
                out += REF[g](vals[a:b], s)
        else:
            # continuing stream: reference = shuffle of the concatenation done unit by unit with one RNG.
            if g == "py3":
                r = random.Random(s); out = []
                for a, b in zip(us[:-1], us[1:]):
                    x = vals[a:b]; r.shuffle(x); out += x
            elif g == "np":
                r = np.random.RandomState(s); out = []
                for a, b in zip(us[:-1], us[1:]):
                    x = np.array(vals[a:b]); r.shuffle(x); out += x.tolist()
            elif g == "py27":
                r = random.Random(s); out = []
                for a, b in zip(us[:-1], us[1:]):
                    x = vals[a:b]
                    for i in reversed(range(1, len(x))):
                        j = int(r.random() * (i + 1)); x[i], x[j] = x[j], x[i]
                    out += x
            elif g == "d48":
                code = ("srand(%d); my @u=(%s); my @v=@ARGV; my @o; for my $k (0..$#u-1){ push @o, shuffle(@v[$u[$k]..$u[$k+1]-1]); } print join(',',@o)"
                        % (s, ",".join(map(str, us))))
                o = subprocess.run(["perl", "-MList::Util=shuffle", "-e", code] + [str(v) for v in vals], capture_output=True, text=True).stdout
                out = [int(v) for v in o.split(",")]
            else:
                st = SP.glibc_stream(s, 4000); k = 0; out = []
                for a, b in zip(us[:-1], us[1:]):
                    x = vals[a:b]; nl = len(x)
                    while True:
                        nl -= 1
                        if nl == 0: break
                        j = int((nl + 1.0) * (st[k] / 2147483648.0)); k += 1
                        x[nl], x[j] = x[j], x[nl]
                    out += x
        res[f"units_{g}_{mode}"] = apply(g, s, vals, os.path.join(HERE, "units_sect_join.txt"), mode) == out
res["python"] = sys.version.split()[0]; res["numpy"] = np.__version__
res["perl_List_Util"] = subprocess.run(["perl", "-MList::Util", "-e", "print $List::Util::VERSION"], capture_output=True, text=True).stdout
res["ALL_OK"] = all(v for k, v in res.items() if isinstance(v, bool) and k != "glibc_4294967295")
json.dump(res, open(os.path.join(HERE, "validate_sh2.json"), "w"), indent=1)
print(json.dumps(res))
