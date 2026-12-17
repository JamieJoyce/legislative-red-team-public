#!/usr/bin/env python3
"""Validate one unit's findings file: python3 -I work/validate.py work/out/<UNIT>.json"""
import json,re,sys,os
HERE=os.path.dirname(os.path.abspath(__file__))
B=json.load(open(os.path.join(HERE,'..','bill','baaja.json')))['blocks']
TEXT={b['id']:b['text'] for b in B}
path=sys.argv[1];unit=os.path.basename(path).split('.')[0]
D=json.load(open(path,encoding='utf-8'))
iss=[]
KINDS={'defect','risk','tradeoff','notice'};SEV={'critical','significant','minor'};CONF={'high','medium','low'}
DET={'word','structure','absence','external'}
def blocks_with(s): return [k for k,t in TEXT.items() if s in t]
def walk_strings(o,p=''):
    if isinstance(o,dict):
        for k,v in o.items(): yield from walk_strings(v,p+'.'+k)
    elif isinstance(o,list):
        for i,v in enumerate(o): yield from walk_strings(v,p+'.'+str(i))
    elif isinstance(o,str): yield p,o
for p,s in walk_strings(D):
    if '—' in s or '–' in s: iss.append('dash in '+p)
ids=set();spans=[]
for f in D.get('findings',[]):
    fid=f.get('id','?')
    if not re.fullmatch(unit+r'\d+',fid): iss.append(f'{fid}: id must be {unit}1, {unit}2 ...')
    if fid in ids: iss.append(fid+': duplicate id')
    ids.add(fid)
    for k in('kind','sev','conf','fam','pat','det','title','plain','tech','use','s','am'):
        if k not in f: iss.append(f'{fid}: missing {k}')
    if f.get('kind') not in KINDS: iss.append(fid+': bad kind')
    if f.get('sev') not in SEV: iss.append(fid+': bad sev')
    if f.get('conf') not in CONF: iss.append(fid+': bad conf')
    if f.get('det') not in DET: iss.append(fid+': bad det')
    a=f.get('a')
    anc=[x for x in (a if isinstance(a,list) else [a]) if x]
    if f.get('det')=='absence':
        if not f.get('where'): iss.append(fid+': absence finding needs "where"')
    elif not anc: iss.append(fid+': needs an anchor "a" unless det is absence')
    for x in anc:
        ctx=x.get('ctx') or x.get('q','')
        if x.get('ctx') and x['q'] not in x['ctx']: iss.append(f'{fid}: q is not inside ctx'); continue
        hit=blocks_with(ctx)
        if not hit: iss.append(f'{fid}: anchor text not found verbatim in any block: {ctx[:70]!r}'); continue
        if len(hit)>1: iss.append(f'{fid}: anchor ctx appears in {len(hit)} blocks ({hit[:4]}), the page highlights only the first ({hit[0]}); lengthen ctx so it is unique')
        bid=hit[0];st=TEXT[bid].find(ctx)+ctx.find(x['q']);spans.append((bid,st,st+len(x['q']),fid))
    for s in f.get('s',[]):
        if not (s.get('l') and s.get('u','').startswith('http')): iss.append(fid+': source needs l and an http u')
    for am in f.get('am',[]):
        for k in('id','label','instr','ops','cost'):
            if k not in am: iss.append(f'{fid} {am.get("id")}: amendment missing {k}')
        for op in am.get('ops',[]):
            if op.get('t')=='replace':
                if not op.get('q') or not blocks_with(op['q']): iss.append(f'{fid} {am.get("id")}: replace target not found verbatim: {op.get("q","")[:60]!r}')
            elif op.get('t')=='insert':
                t=op.get('after') or op.get('before')
                if not t or not blocks_with(t): iss.append(f'{fid} {am.get("id")}: insert anchor not found verbatim: {str(t)[:60]!r}')
            else: iss.append(f'{fid}: op type must be replace or insert')
            if 'w' not in op: iss.append(f'{fid}: op needs w')
    t=f.get('title','')
    n=len(t.split())
    if not(10<=n<=30) or not t.endswith('.'): iss.append(f'{fid}: title must be 10 to 30 words ending with a period (has {n})')
    tw=f.get('two')
    if tw:
        for v in tw.get('views',[]):
            if not v.get('s'): iss.append(f'{fid}: every two-sided view needs a source (documented positions only)')
spans.sort()
for i,x in enumerate(spans):
    for y in spans[i+1:]:
        if x[0]==y[0] and y[1]<x[2]: iss.append(f'overlapping highlights {x[3]} and {y[3]} in {x[0]}; anchor one of them on different words')
print('findings',len(D.get('findings',[])),'notes',len(D.get('notes',[])))
print('ISSUES',len(iss));[print(' -',i) for i in iss]
sys.exit(1 if iss else 0)
