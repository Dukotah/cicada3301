"""Record lane 267: arithmetic-sequence streams (phi, sigma, tau, pi, mu, squares...)."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
EXP = "EXP-267-ARITH-STREAMS"


def has(tok):
    r = subprocess.run(LED + ["search", tok], capture_output=True, text=True)
    return tok in r.stdout


def main():
    if not has(EXP):
        subprocess.run(LED + [
            "experiment", "--id", EXP, "--lane", "267",
            "--question", "Is LP2 enciphered with a keyless arithmetic stream other than the primes?",
            "--method",
            "Same validated sweep as lane 264 (sliding-window key, English rune-bigram score, all starts) over ten streams "
            "reduced mod 29: phi(n), sigma(n), tau(n), pi(n), mu(n), n^2, n^3, 2^n, Fibonacci, triangular numbers, n = 0..300000, "
            "both signs (analysis/lane_267_arith_scan.py).",
            "--result",
            "No page reaches English. Best per file: p15-22 tau -4.982 (z 3.66), p23-26 pi -4.786 (z 3.59), p27-32 sigma -4.929 "
            "(z 3.65), p33-39 sigma -4.944 (z 3.71), p40-53 tau -5.023 (z 3.56), p54-55 tau -4.485 (z 4.57). The threshold for a "
            "real decode is -3.5, since the planted control reaches -2.741 and noise is -5.2. No hits.",
            "--verdict", "negative",
            "--artifact", "analysis/lane_267_arith_scan.py",
        ], check=True)
        print("experiment added")
    subprocess.run(LED + ["attach", "--id", "K-COR-35",
                          "--evidence", "analysis/lane_267_arith_scan.py"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
