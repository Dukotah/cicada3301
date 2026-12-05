"""Derive candidate key streams from Cicada-published material."""
import re, os, glob, pickle, lp
SRC=[]
for root in ('DATA/ky','DATA/iddqd'):
    for f in glob.glob(root+'/**/*',recursive=True):
        if os.path.isdir(f) or '/.git/' in f: continue
        if 'liber-primus__transcription' in f or '/liber-primus/pages' in f or 'runes-text' in f: continue
        if os.path.getsize(f)>3_000_000: continue
        try: t=open(f,encoding='utf-8').read()
        except Exception: continue
        if sum(c.isprintable() or c in '\n\t' for c in t[:2000])<0.95*min(len(t),2000): continue
        SRC.append((f.replace('DATA/',''),t))
keys={}
def add(name,seq):
    seq=[int(x) for x in seq]
    if len(seq)>=20: keys.setdefault(tuple(seq),name)
B32='abcdefghijklmnopqrstuvwxyz234567'
for f,t in SRC:
    for m in re.finditer(r'[0-9a-fA-F]{32,}',t):
        h=m.group(0); b=bytes.fromhex(h[:len(h)//2*2])
        add(f+':hexbytes',b); add(f+':hexnibbles',[int(c,16) for c in h])
    hexblock=''.join(re.findall(r'^[0-9a-f]{40,}$',t,re.M))
    if len(hexblock)>200: add(f+':hexblock_bytes',bytes.fromhex(hexblock[:len(hexblock)//2*2]))
    onions=re.findall(r'\b([a-z2-7]{16}|[a-z2-7]{56})\.onion',t)
    for o in set(onions): add(f+':onion_b32',[B32.index(c) for c in o]*1)
    if onions: add(f+':all_onions_b32',[B32.index(c) for o in onions for c in o])
    nums=re.findall(r'\d+',t)
    if len(nums)>=20: add(f+':numbers_mod29',[int(n) for n in nums]); add(f+':digits',[int(d) for d in ''.join(nums)])
    coords=re.findall(r'-?\d{1,3}\.\d{4,}',t)
    if coords: add(f+':coord_digits',[int(d) for d in ''.join(c.replace('-','').replace('.','') for c in coords)])
    times=re.findall(r'\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}:\d{2}(?::\d{2})?\b',t)
    if len(times)>=3: add(f+':dates_times_digits',[int(d) for d in re.sub(r'\D','',''.join(times))])
    if f.endswith('.asc'):
        body=t.split('-----BEGIN PGP SIGNATURE')[0].split('\n\n',1)[-1]
        r=lp.latin_to_runes(body)
        add(f+':text_runes',r); add(f+':text_gematria',[lp.PRIMES[x] for x in r])
# solved LP plaintext & Gematria
tr=open('DATA/iddqd/liber-primus__translation/liber-primus__translation.txt').read()
r=lp.latin_to_runes(re.sub(r'[\d.]+\s','',tr)); add('LP solved plaintext:runes',r); add('LP solved plaintext:gematria',[lp.PRIMES[x] for x in r])
add('gematria primes',lp.PRIMES*3)
# phone number, known numbers
add('phone 2143909608 + 3301/1033/761', [int(d) for d in '2143909608330110337613301'])
pickle.dump(keys,open('cicada_keys_raw.pkl','wb'))
import collections
print('files read',len(SRC),'unique keys',len(keys),'total key runes',sum(len(k) for k in keys))
print(collections.Counter(n.split(':')[-1] for n in keys.values()).most_common())
