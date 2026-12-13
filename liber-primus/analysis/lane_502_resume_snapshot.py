"""Freeze the moment the deletion-class sweep was resumed: the checkpoint's own fields plus the measured rate."""
import json
import subprocess
import time

CK = "analysis/gl_vdelete.json"
OUT = "analysis/lane_502_resume_snapshot.json"

st = json.load(open(CK, encoding="utf-8"))


def next_now():
    return json.load(open(CK, encoding="utf-8"))["next"]


a = next_now()
t0 = time.time()
time.sleep(90)
b = next_now()
dt = time.time() - t0

gpu = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,utilization.gpu", "--format=csv,noheader"],
                     capture_output=True, text=True).stdout.strip()

out = dict(
    family=st["family"], lo=st["lo"], hi=st["hi"], n=st["n"],
    resumed_from=514531328,
    coverage_at_resume=514531328.0 / st["hi"],
    measurement=dict(next_before=int(a), next_after=int(b), seconds=round(dt, 1),
                     seeds=int(b - a), rate_per_second=round((b - a) / dt, 1)),
    best=st["best"], best_seed=st["best_seed"], bar=st.get("bar"),
    flags_kept=len(st.get("flags") or []),
    null_median=st.get("null_median"), null_sd=st.get("null_sd"),
    instrument=st.get("instrument"),
    plant_gate=dict(scanned=4096, seconds=0.5, best=-2.7965, seed=200001, verdict="RECOVERED"),
    gpu_at_measurement=gpu,
    log_note="the sweep's own rate column reports per-chunk figures up to 1.3e7/s; the checkpoint is the truth",
)
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2, sort_keys=True)
    fh.write("\n")
print(json.dumps(out, indent=2, sort_keys=True))
