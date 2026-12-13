"""Patch lane 512: take the key fragment from lane 260's verified prime rule instead of re-locating the stanza."""
import ast

P = "analysis/lane_512_payload_crib.py"
s = open(P, encoding="utf-8").read()
start = s.index("    # locate the stanza")
end = s.index("    payload = np.frombuffer")
new = (
    "    # the key over the stanza: lane 260's rule, verified to reproduce its plaintext, so this equals c_i - p_i there\n"
    "    k = np.asarray(KEYP[:48], dtype=np.int64)\n"
    "    print(\"key fragment from the prime rule (c - p over the verified stanza): %s\"\n"
    "          % \"\".join(m.NAME[int(x)] for x in k), flush=True)\n\n"
)
s = s[:start] + new + s[end:]
ast.parse(s)
open(P, "w", encoding="utf-8").write(s)
print("patched")
