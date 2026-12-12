"""Infer the 10 missing results from the league table.
Run from any folder: python tools/infer_missing_results.py
Reads data/seasons/2026/inputs/matches-before-inference.json and league-table-tony.json.
Writes data/seasons/2026/inputs/matches-reinferred.json. It never changes matches.json."""
import json,itertools,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SEASON=ROOT/'data'/'seasons'/'2026'
doc=json.load(open(SEASON/'inputs'/'matches-before-inference.json',encoding='utf-8'))
d=doc['matches']
T={r['name']:(r['played'],r['won'],r['drawn'],r['points']) for r in json.load(open(SEASON/'league-table-tony.json',encoding='utf-8'))['rows']}
print('points inconsistent:',[k for k,v in T.items() if v[1]*3+v[2]!=v[3]])
K=collections.defaultdict(lambda:[0,0]);P=collections.Counter();nulls=[]
for i,m in enumerate(d):
    r=m['result']; known=r and r.get('source')!='inferred'
    for side,ps in (('Whites',m['whites']),('Colours',m['colours'])):
        for p in ps:
            P[p]+=1
            if not known: continue
            if r['winner']=='Draw': K[p][1]+=1
            elif r['winner']==side: K[p][0]+=1
    if not known: nulls.append(i)
print('nulls',len(nulls),'players not in table:',[p for p in P if p not in T])
print('played mismatches:',{p:(P[p],T[p][0]) for p in T if P[p]!=T[p][0]})
need={p:(T[p][1]-K[p][0],T[p][2]-K[p][1]) for p in T}
def tally(c):
    W=collections.Counter();D=collections.Counter()
    for i,o in zip(nulls,c):
        m=d[i]
        for side,ps in (('W',m['whites']),('C',m['colours'])):
            for p in ps:
                if o=='D': D[p]+=1
                elif o==side: W[p]+=1
    return W,D
res=[]
for c in itertools.product('WCD',repeat=len(nulls)):
    W,D=tally(c)
    err=sum(abs(W[p]-need[p][0])+abs(D[p]-need[p][1]) for p in T)
    res.append((err,c))
res.sort()
print([e for e,_ in res[:8]])
e,c=res[0]
print('best err',e,'ties at best:',sum(1 for x,_ in res if x==e))
for x,cc in res[:6]: print(x,dict(zip([d[i]['match_date'][5:] for i in nulls],cc)))
W,D=tally(c)
for p in T:
    if (W[p],D[p])!=need[p]: print('resid',p,'table-implied',need[p],'fit',(W[p],D[p]))
print('--- margins')
for gi,i in enumerate(nulls):
    best_alt={}
    for o in 'WCD':
        e=min(x for x,cc in res if cc[gi]==o)
        best_alt[o]=e
    print(d[i]['match_date'],c[gi],best_alt)
inf=dict(zip([d[i]['match_date'] for i in nulls],c))
name={'W':'Whites','C':'Colours','D':'Draw'}
for m in d:
    if m['match_date'] in inf:
        m['result']={"winner":name[inf[m['match_date']]],"whites_score":None,"colours_score":None,"raw_text":None,"source":"inferred"}
json.dump(doc,open(SEASON/'inputs'/'matches-reinferred.json','w',encoding='utf-8'),indent=4,ensure_ascii=False)
print('wrote',SEASON/'inputs'/'matches-reinferred.json','(compare with matches.json before using it)')
