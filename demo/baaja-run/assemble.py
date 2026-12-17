import json,re
W=json.load(open('out/W.json'))
B=json.load(open('../bill/baaja.json'))['blocks']
TEXT={b['id']:b['text'] for b in B};ORD={b['id']:i for i,b in enumerate(B)}
links=json.load(open('links.json')) if __import__('os').path.exists('links.json') else {}
F=[]
for u in 'ABCDFGHJK':
    for f in json.load(open(f'rev/{u}.json'))['findings']:
        F.append(f)
def pos(f):
    a=f.get('a');a=a[0] if isinstance(a,list) else a
    if a:
        ctx=a.get('ctx') or a['q']
        for b in B:
            if ctx in b['text']: return ORD[b['id']]
    return None
# absence findings follow the previous finding of the same unit
last={}
keyed=[]
for f in F:
    p=pos(f);u=f['id'][0]
    if p is None: p=last.get(u,0)+0.5
    last[u]=p;keyed.append((p,f))
keyed.sort(key=lambda x:x[0])
A={k:W[k] for k in ['id','short','cite','sponsor','status','sourceUrl','cls','purpose']}
A['id']='baaja'
A['findings']=[f for _,f in keyed]
for k in ['promises','questions','bigger','stake','conflicts','conf_note']: A[k]=W[k]
A['conflicts']=[c for c in A['conflicts'] if not c.get('unverified')]
for c in A['conflicts']: c.pop('unverified',None)
for kind in ('promises','questions'):
    for i,x in enumerate(A[kind]):
        x['f']=links.get(kind,{}).get(str(i),x.get('f',[]))
ids={f['id'] for f in A['findings']}
for kind in ('promises','questions','conflicts'):
    for x in A[kind]:
        bad=[i for i in x.get('f',[]) if i not in ids]
        assert not bad,(kind,bad)
json.dump(A,open('../lrt/demo/analysis/baaja.json','w'),ensure_ascii=False,indent=1)
print(len(A['findings']),'findings')
