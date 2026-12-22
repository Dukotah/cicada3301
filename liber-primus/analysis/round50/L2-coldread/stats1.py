import sys, json, math
sys.path.insert(0,'.')
from lpload import *
import numpy as np
from collections import Counter
P=pages()[:55]
allx=[i for p in P for i in idx(p)]
x=np.array(allx); N=len(x)
def ioc(a):
    c=np.bincount(a,minlength=29); n=len(a); return (c*(c-1)).sum()/(n*(n-1))
print('N',N,'IoC',ioc(x),'x29',ioc(x)*29)
c=np.bincount(x,minlength=29)
print('freq', {TRANSLIT[i]:int(c[i]) for i in np.argsort(-c)})
chi=((c-N/29)**2/(N/29)).sum(); print('chi2 uniform',chi,'df28')
# differences
for lag in range(1,8):
    d=(x[lag:]-x[:-lag])%29
    dc=np.bincount(d,minlength=29)
    print('lag',lag,'d0',dc[0],'exp',round((N-lag)/29,1),'chi',round(((dc-(N-lag)/29)**2/((N-lag)/29)).sum(),1), 'top', [(int(k),int(dc[k])) for k in np.argsort(-dc)[:4]],'bot',[(int(k),int(dc[k])) for k in np.argsort(dc)[:4]])
# solved-plaintext stats for reference
sp=json.load(open(r'C:/Users/dukot/projects/cicada3301/liber-primus/SOLVED-PAGES.json',encoding='utf8'))
