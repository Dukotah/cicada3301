"""R50-L4 zoo IoC 'crossers' re-check: list every decode over the zoo-null IoC maximum with its interrupter-off twin,
its LM z, its raw IoC, the IoC of the raw ciphertext window and of the decode's F count, and decode it again with
an independent check: the same key with its VALUES randomly relabelled (a bijection of Z29 preserves the key's
structure -- period, constancy, low entropy -- but not any specific plaintext).  -> recheck_zoo.json"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zoolib as Z, zoo_seq, run_zoo as RZ
CELLS = ["v_s-1_i0", "v_s-1_i1", "v_s+1_i0", "v_s+1_i1", "v-1_s-1_i0", "v-1_s-1_i1", "v-1_s+1_i0", "v-1_s+1_i1"]

R = np.load(os.path.join(Z.D, "zoo_real.npz")); Nn = np.load(os.path.join(Z.D, "zoo_null.npz"))
r, nu = R["out"], Nn["out"]; names = list(R["names"]); starts = R["starts"]; lc = R["lcaps"]
ok = lc >= 50
def zs(ix):
    zr = np.full(r.shape[:-1], -99.0); zn = np.full(nu.shape[:-1], -99.0)
    for intr in (0, 1):
        cs = [c for c in range(8) if c % 2 == intr]
        a = nu[..., ix][:, :, :, cs, :]; m = a.mean(axis=(0, 2, 3), keepdims=True); s = a.std(axis=(0, 2, 3), keepdims=True) + 1e-9
        zr[:, :, :, cs, :] = (r[..., ix][:, :, :, cs, :] - m) / s
        zn[:, :, :, cs, :] = (a - m) / s
    zr[:, ~ok] = -99; zn[:, ~ok] = -99
    return zr, zn
zi, zin = zs(2); zl, _ = zs(0)
bar = zin.max()
ct, st_, lcaps, lm = RZ.setup()
zoo = zoo_seq.zoo()
rng = np.random.default_rng(50413)
rows = []
for idx in zip(*np.nonzero(zi > bar)):
    k, si, of, c, rg = map(int, idx)
    twin = c - (c % 2)
    key = zoo[names[k]]
    vm1, sg, intr = c >> 2, (c >> 1) & 1, c & 1
    st, L = int(starts[si]), int(lc[si])
    w = ct[st:st + L].astype(int); cnt = np.bincount(w, minlength=29)
    ioc_ct = 29 * (cnt * (cnt - 1)).sum() / (L * (L - 1))
    # relabelled-key control: 50 random bijections of the key values, same decode
    ctl = []
    for _ in range(50):
        perm = rng.permutation(29)
        kk = perm[key]
        _, Ld, cc, _ = Z.decode(ct, st, kk, of, 1 if sg else -1, vm1, intr, lm, rg, L, W=4, counts=True)
        t = cc.sum(); ctl.append(29 * (cc * (cc - 1)).sum() / max(1, t * (t - 1)))
    _, Ld, cc, _ = Z.decode(ct, st, key, of, 1 if sg else -1, vm1, intr, lm, rg, L, W=4, counts=True)
    rows.append(dict(seq=names[k], start=st, offset=of, cell=CELLS[c], reg=["ENG", "LAT"][rg], L=int(r[k, si, of, c, rg, 1]),
                     ioc=float(r[k, si, of, c, rg, 2]), z_ioc=float(zi[k, si, of, c, rg]),
                     z_ioc_intr_off_twin=float(zi[k, si, of, twin, rg]), z_ll=float(zl[k, si, of, c, rg]),
                     F_frac=float(cc[0] / max(1, cc.sum())), ioc_cipher_window=float(ioc_ct),
                     ctl_relabelled_mean=float(np.mean(ctl)), ctl_relabelled_max=float(np.max(ctl)),
                     ioc_redecode=float(29 * (cc * (cc - 1)).sum() / max(1, cc.sum() * (cc.sum() - 1)))))
    print(rows[-1], flush=True)
json.dump(dict(bar=float(bar), n=len(rows), rows=rows), open(os.path.join(HERE, "recheck_zoo.json"), "w"), indent=1)
