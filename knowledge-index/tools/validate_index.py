#!/usr/bin/env python3
"""Validate the index: required fields, controlled values, unique ids, and that every quote,
source example and source cue appears literally in the source text file.
Run from anywhere: python3 knowledge-index/tools/validate_index.py [folder holding the extracted source text]
The folder defaults to sources/text in this repository. A second argument names a different index folder."""
import json,os,re,sys,glob,collections
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC=sys.argv[1] if len(sys.argv)>1 else os.path.join(ROOT,'sources','text')
IDX=sys.argv[2] if len(sys.argv)>2 else os.path.join(ROOT,'knowledge-index')
def n2(s): return re.sub(r'[^a-z0-9]+','',s.lower())
schema=json.load(open(os.path.join(IDX,'schema','record.schema.json')))
types=set(schema['properties']['type']['enum']); req=schema['required']
texts={}
def text(sid):
    if sid not in texts:
        p=glob.glob(os.path.join(SRC,'*',sid+'.txt'))
        texts[sid]=n2(open(p[0],encoding='utf-8',errors='replace').read()) if p else None
    return texts[sid]
err=collections.Counter();ids=set();n=0
for l in open(os.path.join(IDX,'records.jsonl')):
    r=json.loads(l);n+=1
    for k in req:
        if k not in r: err['missing:'+k]+=1
    if r['record_id'] in ids: err['duplicate_id']+=1
    ids.add(r['record_id'])
    if r['type'] not in types: err['bad_type']+=1
    if not r['source']['statement']: err['empty_statement']+=1
    if not r['source']['quotes'] and not r['source']['pdf_transcriptions']: err['no_quote']+=1
    T=text(r['source_id'])
    if T is None: err['source_text_not_found']+=1; continue
    for fld in('quotes','examples','cues'):
        for v in r['source'][fld]:
            s=v if isinstance(v,str) else json.dumps(v,ensure_ascii=False)
            if n2(s) not in T: err['not_literal:'+fld]+=1
print(n,'records checked');print('errors:',dict(err) if err else 'none')
sys.exit(1 if err else 0)
