"""Filter cicada_keys_raw.pkl (from keys_raw.py) to Cicada-authored sources -> cicada_keys_raw_f.pkl.
Community solver code, chat dumps and media coverage are excluded; see keys.py for the extraction itself."""
import pickle
PREFIXES = ('ky/pgp', 'ky/puzzles', 'ky/liber-primus', 'ky/timeline', 'LP solved', 'gematria', 'phone', 'iddqd')
k = pickle.load(open('cicada_keys_raw.pkl', 'rb'))
keep = {s: n for s, n in k.items() if n.startswith(PREFIXES)}
pickle.dump(keep, open('cicada_keys_raw_f.pkl', 'wb'))
print(len(keep), 'keys,', sum(map(len, keep)), 'values')
