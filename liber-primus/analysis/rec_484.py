"""Record the C13 limit under a free id: K-OPEN-20 was already an established claim about six-rune closures."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def main():
    have = {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}
    cid = "K-OPEN-24"
    if cid in have:
        print("present", cid)
        return 0
    cmd = LED + ["claim", "--id", cid, "--section", "5. Constructions still open", "--lane", "523",
                 "--epistemic", "open",
                 "--text",
                 "A two-layer read of a single page cannot carry the two-layer hypothesis: upstream's C13 crossing "
                 "shows V-TWOLAYER is non-identifiable at L=240 in the COLLIDE direction - a rival independent English "
                 "plaintext with a legal shift trajectory reproduces the ciphertext rune for rune at 0.88 and 0.95 of "
                 "plants on fresh seeds, with the gate rejecting an echo of the true reading and any over-budget free "
                 "shift.  So K-OPEN-08 stays open only against independent support, and 'it scores as English' is not "
                 "that support.",
                 "--detail",
                 "What would count: the same shift trajectory reading a second page, a jump-count distribution matching "
                 "the published second-layer rate of ~0.186, or a RECOVER-direction result rather than a COLLIDE one.  "
                 "The result is deliberately narrow - L=240, that one rate, that one construction - and upstream says "
                 "so itself; recorded here because a lane that read a two-layer page at 0.819 was announced in this "
                 "campaign's commit history as a reading, and this is the reason it must not be treated as one.",
                 "--evidence", "docs/UPSTREAM-SYNC-2026-12-13.md",
                 "--evidence", "challenges/examples/c13_collide_luxia.py"]
    subprocess.run(cmd, check=True)
    print("recorded", cid)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
