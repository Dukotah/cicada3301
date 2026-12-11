#!/bin/bash
# verify the archived paste against the Cicada key, and the corpus copy of the same message, in one throwaway keyring
R=/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/corpus
export GNUPGHOME=$(mktemp -d)
gpg --batch --quiet --import "$R/A-primary-artifacts/ibotpeaches/keys/67F363C61BA8FB6FDBA9C47D0670B0E57A35090F.asc" 2>&1 | tail -2

echo "=== keyring:"
gpg --batch --list-keys --with-colons 2>/dev/null | awk -F: '/^pub/{print "  key", $5}'

echo "=== corpus copy (welcome-again.asc):"
gpg --batch --verify "$R/A-primary-artifacts/ibotpeaches/messages/2013/welcome-again.asc" 2>&1 | tail -3

echo "=== corpus copy (2013-01-opening-book-code.asc):"
gpg --batch --verify "$R/A-primary-artifacts/pgp/messages/2013-01-opening-book-code.asc" 2>&1 | tail -3

echo "=== archived paste b0rEM6mG, raw:"
gpg --batch --verify "$R/C-community/forums/pastebin/b0rEM6mG.body" 2>&1 | tail -3

echo "=== archived paste b0rEM6mG, CRLF stripped:"
tr -d '\r' < "$R/C-community/forums/pastebin/b0rEM6mG.body" > /tmp/pb_lf.asc
gpg --batch --verify /tmp/pb_lf.asc 2>&1 | tail -3

echo "=== does the pasted body hash to the signed body of the corpus copy?"
python3 - <<'PY'
import re, hashlib, pathlib
R = pathlib.Path("/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/corpus")
def body(p):
    t = p.read_bytes().replace(b"\r\n", b"\n")
    m = re.search(rb"-----BEGIN PGP SIGNED MESSAGE-----\n(?:[^\n]*\n)*?\n", t)
    s = t.find(b"-----BEGIN PGP SIGNATURE-----")
    return t[m.end():s].rstrip(b"\n")
a = body(R / "A-primary-artifacts/ibotpeaches/messages/2013/welcome-again.asc")
b = body(R / "C-community/forums/pastebin/b0rEM6mG.body")
print("  corpus body  %d B  sha %s" % (len(a), hashlib.sha256(a).hexdigest()[:16]))
print("  paste  body  %d B  sha %s" % (len(b), hashlib.sha256(b).hexdigest()[:16]))
print("  identical:", a == b)
PY
