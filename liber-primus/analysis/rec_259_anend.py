"""Record lane 259-263: the AN END page keystream is (prime - 1) mod 29.

Idempotent: re-running does nothing once the claim and experiment are present.
"""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]

CLAIM = "K-COR-34"
EXP = "EXP-259-TOTIENT"


def has(tok):
    r = subprocess.run(LED + ["search", tok], capture_output=True, text=True)
    return tok in r.stdout


def main():
    if not has(EXP):
        subprocess.run(LED + [
            "experiment",
            "--id", EXP,
            "--lane", "259",
            "--question", "Is the AN END page (relikd p56 / printed 73) enciphered with the keystream (prime_i - 1) mod 29 over consecutive primes?",
            "--method",
            "From data/sources/relikd_p56_an_end.txt take the two rune blocks (45 and 40 runes) and the known English of the page. "
            "Compute the required key k_i = c_i - p_i mod 29 under the known plaintext, build KEY = (q-1) mod 29 for consecutive primes q "
            "and compare; then decode with KEY alone, sweeping the stream start to test stanza 2 independently (analysis/lane_259c_align.py, "
            "lane_260_prime_minus_one.py, lane_261_anend_decrypt.py, lane_263_anend_std.py). "
            "The alphabet order matters: the published Gematria Primus puts ior (IA) before ear (EA); with the opposite order one rune of stanza 1 "
            "fails and with the published order it does not, which fixes the order from the data.",
            "--result",
            "Stanza 1 (45 runes) decodes 45/45 exactly, in order, with keys 0..44, to AN END WITHIN THE DEEP WEB THERE EXISTS A PAGE THAT HASHES TO; "
            "the required key stream equals (prime-1) mod 29 for q = 2..197 with no deviations, so the chance of the match being accidental is 29^-45. "
            "Stanza 2 under the continued stream (keys 45..84) decodes 39/40 to IT IS THE DUTY OF EVERY PILGRIM TO SEEK OUT THIS PAGE, "
            "with EVERY spelt EUERY as on the page; the single failing position (11, the F of OF) needs key 0 where the stream supplies 7, "
            "i.e. either a prime whose value is 1 mod 29 was drawn there or the transcribed glyph is f where the page has w.",
            "--verdict", "pass",
            "--artifact", "analysis/lane_263_anend_std.py",
            "--artifact", "analysis/lane_259c_align.py",
            "--artifact", "analysis/lane_260_prime_minus_one.py",
            "--artifact", "analysis/lane_261_anend_decrypt.py",
        ], check=True)
        print("experiment added")
    else:
        print("experiment present")

    if not has(CLAIM):
        subprocess.run(LED + [
            "claim",
            "--id", CLAIM,
            "--section", "cipher mechanism",
            "--lane", "263",
            "--epistemic", "established",
            "--text",
            "The AN END page is enciphered rune-wise as c = p + (q_i - 1) mod 29 with q_i the consecutive primes from 2 and both texts in "
            "Gematria Primus order (F U TH O R C G W H N I J EO P X S T B E M L NG OE D A AE Y IA EA).",
            "--detail",
            "Verified on the page's own known English: stanza 1 is 45/45 exact over keys from prime 2, stanza 2 is 39/40 over keys 45..84. "
            "The key for a rune is therefore the predecessor of a prime, i.e. phi(q) at primes, which is why the parable of the page is prime-fixed "
            "(1259 x 1031 x 1229 = 1595277641). No key material is secret: the stream is fully determined by the primes, so this page carries no "
            "key and cannot be evidence for a book-wide key. Open: the one deviating rune of stanza 2, and whether any LP2 page uses the same stream.",
            "--evidence", "analysis/lane_263_anend_std.py",
            "--evidence", "analysis/lane_259c_align.py",
            "--evidence", "analysis/lane_260_prime_minus_one.py",
            "--evidence", "analysis/lane_261_anend_decrypt.py",
            "--experiment", EXP,
        ], check=True)
        print("claim added")
    else:
        print("claim present")

    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
