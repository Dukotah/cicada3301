import re,collections,math,pickle,zlib,hashlib
T=open('DATA/FlareZ123_liber-primus/resources/transcriptions/liber_primus_master.txt',encoding='utf-8').read()
i=T.index('3N-3p-2l'); j=T.index('1r-2c-2q-3o-30-0a-39-1K')+len('1r-2c-2q-3o-30-0a-39-1K')
tok=re.findall(r'\b([0-9][0-9A-Za-z])\b',T[i:j]); print('cells',len(tok))
A='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
vals=[int(t[0])*60+A.index(t[1]) for t in tok]
print('min',min(vals),'max',max(vals),'distinct',len(set(vals)),'second chars used',''.join(sorted(set(t[1] for t in tok))))
b=bytes(v for v in vals if v<256); print('cells >255:',sum(v>255 for v in vals))
c=collections.Counter(vals); print('most repeated values',c.most_common(6))
print('expected distinct for 256 random bytes ~',round(256*(1-math.exp(-1))),'| observed',len(set(vals)))
print('hex',b.hex())
for nm,f in (('zlib',zlib.decompress),('deflate',lambda x:zlib.decompress(x,-15))):
    try: print(nm,f(b)[:30])
    except Exception: print(nm,'fails')
# value range 0..255? which values never appear
missing=[v for v in range(256) if v not in c]; print('missing count',len(missing))
pickle.dump(vals,open('panel256.pkl','wb'))
