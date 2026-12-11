"""Record lane 274: the complete generator (F-escape) swept over every start."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
EXP = "EXP-274-ESCAPE-SWEEP"
CLAIM = "K-COR-39"


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


def main():
    if not has(EXP):
        subprocess.run(LED + [
            "experiment", "--id", EXP, "--lane", "274",
            "--question",
            "Do the unsolved LP2 pages use the complete AN END generator, with the F-escape rule, from any start in the prime stream?",
            "--method",
            "Decode each of the six LP2 files with a vectorised DP over the offset o = s - i: the normal branch consumes one prime, "
            "the escape branch is taken only where the ciphertext rune is F and leaves the stream index untouched, so a path drifts "
            "backwards by one offset per escape. Every start in 0..19999 is initialised at once and scored with the English rune-bigram "
            "table (analysis/lane_274_escape_sweep.py). The same code is run on English enciphered with this rule at prime 12345 as a "
            "control.",
            "--result",
            "Control: the planted page comes back at -2.7438 against its own -2.7406, i.e. English level, so the sweep sees an escaped "
            "page when one is there (the reported offset drifts, as escapes make the offset decrease, which is expected). No LP2 page "
            "reaches that level: best scores are p15-22 -4.673, p23-26 -4.621, p27-32 -4.654, p33-39 -4.734, p40-53 -4.663, "
            "p54-55 -4.515, against a threshold of -3.5. This is the escape-aware version of EXP-264-PRIMESTREAM-LP2, which was "
            "blind to escapes.",
            "--verdict", "negative",
            "--artifact", "analysis/lane_274_escape_sweep.py",
        ], check=True)
    else:
        print("experiment present")

    if not has(CLAIM):
        subprocess.run(LED + [
            "claim", "--id", CLAIM, "--section", "cipher mechanism", "--lane", "274",
            "--epistemic", "bounded",
            "--text",
            "LP2 is not enciphered with the complete AN END generator - c = p + (q_s - 1) mod 29 with a plaintext F written "
            "literally and consuming no prime - from any start in the first 20000 primes.",
            "--detail",
            "The escape-aware DP of EXP-274-ESCAPE-SWEEP recovers a planted escaped page at -2.7438 and the real AN END page at "
            "-2.7712 (EXP-273-ESCAPE-CTRL), while all six unsolved files stay at or below -4.51. Reopen if the start is derived per "
            "page rather than taken from the prime list (for example from the page's own numbers or the 256-byte payload), if the "
            "generator is a second layer under another cipher, or if the stream is not the primes but another sequence carried with "
            "the same escape convention.",
            "--evidence", "analysis/lane_274_escape_sweep.py",
            "--evidence", "analysis/lane_273_escape_control.py",
            "--experiment", EXP,
        ], check=True)
    else:
        print("claim present")

    subprocess.run(LED + ["attach", "--id", "K-COR-38", "--evidence", "analysis/lane_274_escape_sweep.py"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
