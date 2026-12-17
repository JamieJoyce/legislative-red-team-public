#!/usr/bin/env python3
"""Compare two taggings of the same records (the spot-check of pass 1, docs/m0-merge-plan.md).

  python3 knowledge-index/tools/compare_tags.py <first.jsonl>[,<more.jsonl>...] <second.jsonl>

The first argument is one or more tag files from the first tagger. The second is the independent
tagger's file for a sample of those records. Reports, over the sampled records:
  roles     for each role, the share of records where one tagger gave it and the other did not
  patterns  share where the pattern answers disagree. Standard links are ignored (decision D15).
            Two answers agree when both have no pattern, or when they share at least one pattern id.
  limits: 10 percent each on the roles pattern_evidence, cue, statement_of_law and technique;
          15 percent on patterns.
  A record one tagger calls `cue` and the other calls `pattern_evidence` counts against both of
  those limits, which is intended: that is the most consequential way two taggings can differ,
  because it decides whether the thing reaches a reader as a finding or as something to look at.
  Records used as worked examples in the tagger's brief are left out of the comparison.
Exit status is always 0; this script reports and does not gate.
"""
import json,os,sys,collections
def load(paths):
    d={}
    for p in paths.split(','):
        for l in open(p,encoding='utf-8'):
            if l.strip(): t=json.loads(l);d[t['record_id']]=t
    return d
def pats(t): return {p['id'] for p in t['patterns'] if p['adds']!=['standard']}
def main():
    if len(sys.argv)!=3: sys.exit(__doc__)
    A=load(sys.argv[1]);B=load(sys.argv[2])
    ex={r['record_id'] for r in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'agents','tagger','examples','input.json'),encoding='utf-8'))}
    ids=[i for i in B if i in A and i not in ex];n=len(ids)   # worked examples are left out: both taggers were shown their answers
    rd=[i for i in ids if set(A[i]['roles'])!=set(B[i]['roles'])]
    by=collections.Counter()
    for i in rd:
        for r in set(A[i]['roles'])^set(B[i]['roles']): by[r]+=1
    pd=[i for i in ids if not((not pats(A[i]) and not pats(B[i])) or (pats(A[i])&pats(B[i])))]
    kinds=collections.Counter('first only' if pats(A[i]) and not pats(B[i]) else 'second only' if pats(B[i]) and not pats(A[i]) else 'different pattern' for i in pd)
    so=[i for i in ids if A[i]['state_only']!=B[i]['state_only']]
    print('%d records compared'%n)
    print('roles differ in any way: %d (%.0f%%)'%(len(rd),100*len(rd)/n))
    for r,lim in(('pattern_evidence',10),('cue',10),('statement_of_law',10),('technique',10),('finding',None),('disagreement',None),('other',None)):
        print('  %-17s differs on %2d (%.0f%%)%s'%(r,by[r],100*by[r]/n,'; limit %d%%'%lim if lim else '; reported, no limit'))
    lv=[i for i in ids if A[i].get('level','') and B[i].get('level','') and A[i]['level']!=B[i]['level']]
    print('level differs where both say pattern_evidence: %d'%len(lv))
    print('patterns disagree: %d (%.0f%%; limit 15%%)  %s'%(len(pd),100*len(pd)/n,dict(kinds)))
    print('state_only differs: %d (%.0f%%)'%(len(so),100*len(so)/n))
    for name,L in(('ROLES',rd),('PATTERNS',pd)):
        for i in L: print('%s %s | first %s %s | second %s %s'%(name,i,sorted(A[i]['roles']),sorted(pats(A[i])),sorted(B[i]['roles']),sorted(pats(B[i]))))
if __name__=='__main__': main()
