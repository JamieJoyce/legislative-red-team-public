#!/usr/bin/env python3
"""Pass 0 of docs/m0-merge-plan.md: write the short record views, the pattern list and the batches.

  python3 knowledge-index/tools/merge_worklist.py pilot     the three pilot batches (plan, section 11)
  python3 knowledge-index/tools/merge_worklist.py wave N [--exclude a.jsonl,b.jsonl] [--name NAME]
                                                            every batch of wave N (1 to 5), leaving
                                                            out the records already tagged in the
                                                            named tag files
  python3 knowledge-index/tools/merge_worklist.py sample <batch-dir> <n> <seed> <out.json>
                                                            draw n records at random from every
                                                            batch in a folder, for the pass 1
                                                            spot-check. The tagger's own worked
                                                            examples are never drawn, because both
                                                            taggers were shown their answers.

Output goes to build/merge/ (not committed; rebuilt at any time from the index):
  build/merge/patterns.txt           one line per pattern: id | group | how detected | name | plain description
  build/merge/<name>/<batch>.json    a list of short record views, at most 80 per batch

A short view leaves out quotes and examples to keep a batch small. The full record stays in
knowledge-index/records.jsonl and is what the merge passes read.
"""
import json,os,re,sys,random,collections
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(os.path.dirname(HERE))
IDX=os.path.join(ROOT,'knowledge-index');OUT=os.path.join(ROOT,'build','merge')
WAVES={1:('loophole','red_flag'),2:('drafting_principle','best_practice'),3:('method_or_lens',),4:('interpretive_rule','procedural_constraint','conflict'),5:('empirical_finding',)}
PILOT=[('pilot-loophole','loophole','Freund_Standards_of_American_Legislation_1917'),('pilot-redflag','red_flag','Seidman_Assessing_Legislation_Manual_for_Legislators'),('pilot-drafting','drafting_principle','US_House_Legislative_Counsel_Manual_on_Drafting_Style_2022')]
BATCH=80

def records(): return [json.loads(l) for l in open(os.path.join(IDX,'records.jsonl'),encoding='utf-8')]
def flags():
    f=collections.defaultdict(list)
    for l in open(os.path.join(IDX,'AUDIT-fields.txt'),encoding='utf-8'):
        p=l.rstrip('\n').split('\t')
        if len(p)>=2: f[p[0]].append(p[1])
    return f
def sizing():
    p=os.path.join(ROOT,'evaluation-set','trial-2026-11-12','sizing','labels_all.json')
    d=json.load(open(p,encoding='utf-8'));return list(d.values())[0] if len(d)==1 else d
def year(sid):
    m=re.findall(r'(1[89]\d\d|20\d\d)',sid);return int(m[-1]) if m else None
def view(r,F,S):
    v={'record_id':r['record_id'],'source_id':r['source_id'],'source_year':year(r['source_id']),'type':r['type'],'title':r['title'],
       'group':r['family']['existing'] or ('new: '+r['family']['proposed_new'] if r['family']['proposed_new'] else ''),
       'statement':r['source']['statement'],'failure_mode':r['source']['failure_mode'],'exceptions':r['source']['exceptions'],
       'source_cues':r['source']['cues'],'source_fix':r['source']['fix'],'reader_fix':r['reader']['fix'],'reader_note':r['reader']['note'],
       'currency_flag':r['currency_flag'],'federal_applicability':r['federal_applicability']['level']}
    if r['record_id'] in F: v['cleanup_flags']=F[r['record_id']]
    if r['record_id'] in S:
        s=S[r['record_id']];v['sizing_study']={k:s.get(k) for k in('pattern','mechanism','plantable','real_case','difficulty')}
    return v
def write_patterns():
    P=json.load(open(os.path.join(IDX,'existing_patterns.json'),encoding='utf-8'))['patterns']
    os.makedirs(OUT,exist_ok=True)
    with open(os.path.join(OUT,'patterns.txt'),'w',encoding='utf-8') as f:
        for p in P: f.write('%s | %s | %s | %s | %s\n'%(p['id'],p['family'],p['detect'],p['name'],p['plain']))
    return len(P)
def write_batches(name,recs,F,S):
    d=os.path.join(OUT,name);os.makedirs(d,exist_ok=True);n=0
    for i in range(0,len(recs),BATCH):
        n+=1;json.dump([view(r,F,S) for r in recs[i:i+BATCH]],open(os.path.join(d,'%s-%03d.json'%(name,n)),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    return n
def tagged_ids(paths):
    """Record ids already carrying a tag line, read from one or more tagger output files."""
    out=set()
    for p in paths.split(','):
        if not p.strip(): continue
        for l in open(p.strip(),encoding='utf-8'):
            if l.strip(): out.add(json.loads(l)['record_id'])
    return out
def example_ids():
    with open(os.path.join(IDX,'agents','tagger','examples','input.json'),encoding='utf-8') as f:
        return {r['record_id'] for r in json.load(f)}
def draw_sample(batch_dir,n,seed,out):
    """n record views drawn at random from a folder of batches, worked examples left out."""
    recs=[]
    for name in sorted(os.listdir(batch_dir)):
        if name.endswith('.json'): recs+=json.load(open(os.path.join(batch_dir,name),encoding='utf-8'))
    ex=example_ids();pool=[r for r in recs if r['record_id'] not in ex]
    if n>len(pool): sys.exit('asked for %d records, the pool holds %d'%(n,len(pool)))
    rng=random.Random(seed);drawn=rng.sample(pool,n)
    drawn.sort(key=lambda r:[x['record_id'] for x in recs].index(r['record_id']))   # batch order
    os.makedirs(os.path.dirname(os.path.abspath(out)),exist_ok=True)
    json.dump(drawn,open(out,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print('drew %d of %d records (seed %s, %d worked examples left out) to %s'%(n,len(pool),seed,len(recs)-len(pool),out))
def main():
    a=sys.argv[1:]
    if not a or a[0] not in('pilot','wave','sample'): sys.exit(__doc__)
    if a[0]=='sample':
        if len(a)!=5: sys.exit(__doc__)
        return draw_sample(a[1],int(a[2]),a[3],a[4])
    R=records();F=flags();S=sizing();print('patterns listed:',write_patterns())
    if a[0]=='pilot':
        for name,typ,src in PILOT:
            recs=[r for r in R if r['type']==typ and r['source_id']==src][:BATCH]
            write_batches(name,recs,F,S);print(name,len(recs),'records')
    else:
        w=int(a[1]);skip=set();name='wave%d'%w
        for i,x in enumerate(a):
            if x=='--exclude': skip=tagged_ids(a[i+1])
            if x=='--name': name=a[i+1]
        recs=[r for r in R if r['type'] in WAVES[w] and r['record_id'] not in skip]   # records.jsonl is already in source order
        print('wave',w,len(recs),'records in',write_batches(name,recs,F,S),'batches,',len(skip),'already tagged and left out')
if __name__=='__main__': main()
