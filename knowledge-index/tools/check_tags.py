#!/usr/bin/env python3
"""Check a tagger output file against its batch (pass 1 of docs/m0-merge-plan.md).

  python3 knowledge-index/tools/check_tags.py <batch.json> <tags.jsonl>

Checks: one line per record, same ids in the same order; every key present and no others; every
value in its allowed set; every pattern id exists in the library; the cross-field rules of the
brief (law present exactly when the role is, 'other' explained, 'kept' only with a sizing answer,
flagged records resolved); no em dash or en dash. Exit status 0 means the file is valid.
Needs only the Python standard library.
"""
import json,os,sys
HERE=os.path.dirname(os.path.abspath(__file__));IDX=os.path.dirname(HERE)
ROLES={'pattern_evidence','cue','technique','statement_of_law','finding','disagreement','other'}
ADDS={'cue','check','fix','case','example','exception','condition','support','standard'}
KEYS=['record_id','roles','patterns','level','novel_mechanism','technique','law','state_only','plantable','changed_since_source','cleanup','note']
def check(batch,lines,pattern_ids):
    E=[]
    if len(lines)!=len(batch): E.append('expected %d lines, found %d'%(len(batch),len(lines)))
    for i,(rec,line) in enumerate(zip(batch,lines),1):
        rid=rec['record_id']
        def bad(m): E.append('line %d (%s): %s'%(i,rid,m))
        if chr(0x2014) in line or chr(0x2013) in line: bad('contains a dash character')
        try: t=json.loads(line)
        except Exception as e: bad('not valid JSON: %s'%e);continue
        if not isinstance(t,dict): bad('not an object');continue
        if sorted(t)!=sorted(KEYS): bad('keys differ: missing %s extra %s'%(sorted(set(KEYS)-set(t)),sorted(set(t)-set(KEYS))));continue
        if t['record_id']!=rid: bad('record_id is %r'%t['record_id'])
        r=t['roles']
        if not isinstance(r,list) or not r or set(r)-ROLES or len(set(r))!=len(r): bad('bad roles %r'%r);continue
        p=t['patterns']
        if not isinstance(p,list) or len(p)>3: bad('patterns must be a list of at most three');continue
        for x in p:
            if not isinstance(x,dict) or sorted(x)!=['adds','id','why']: bad('bad pattern entry');continue
            if x['id'] not in pattern_ids: bad('unknown pattern id %r'%x['id'])
            if not isinstance(x['adds'],list) or not x['adds'] or set(x['adds'])-ADDS: bad('bad adds %r'%x['adds'])
            # `support` means the record confirms the pattern and adds nothing else, so it is
            # the one value that cannot be combined (brief, `adds`).
            if isinstance(x.get('adds'),list) and 'support' in x['adds'] and x['adds']!=['support']: bad("'support' cannot be combined with another adds value")
            if not str(x['why']).strip(): bad('pattern without a reason')
        if t['level'] not in('text','bigger_picture',''): bad('bad level %r'%t['level'])
        if (t['level']!='')!=('pattern_evidence' in r): bad('level must be set exactly when the role pattern_evidence is present')
        for k in('novel_mechanism','technique','cleanup','note'):
            if not isinstance(t[k],str): bad('%s must be a string'%k)
        only_standard=all(isinstance(x,dict) and x.get('adds')==['standard'] for x in p)
        only_cue=bool(p) and all(isinstance(x,dict) and x.get('adds')==['cue'] for x in p)
        # A cue says where to look; pattern evidence says what fails. One record is not both
        # (close-match rule 6 of the tagger brief, decision D29).
        if 'cue' in r and 'pattern_evidence' in r: bad('a record is either a cue or pattern evidence, never both')
        if 'cue' in r and p and not only_cue: bad("a cue's pattern links all use adds ['cue']")
        if 'cue' in r and t['novel_mechanism']: bad('a cue has no novel mechanism, because it describes no mechanism')
        if 'pattern_evidence' not in r and (t['novel_mechanism'] or (p and not only_standard or only_cue)) and not ('cue' in r and only_cue): bad('pattern link (other than a standard or cue link) or novel mechanism given without the role pattern_evidence')
        # Evidence nothing downstream can use is not evidence. Pass 3 reads only the novel
        # mechanism phrases and pass 4 only the pattern links, so a record marked
        # pattern_evidence with neither never reaches the library (decision D31).
        if 'pattern_evidence' in r and not t['novel_mechanism'].strip() and not [x for x in p if isinstance(x,dict) and x.get('adds')!=['standard']]:
            bad('pattern evidence with no pattern link and no novel mechanism would reach no pass')
        if bool(t['technique'])!=('technique' in r): bad('technique phrase and role technique must go together')
        L=t['law']
        if ('statement_of_law' in r)!=(L is not None): bad('law object and role statement_of_law must go together')
        if L is not None and (not isinstance(L,dict) or sorted(L)!=['question','rule_as_stated'] or not all(str(v).strip() for v in L.values())): bad('bad law object')
        if t['state_only'] not in('yes','no','unsure'): bad('bad state_only')
        if t['plantable'] not in('yes','needs_outside_law','no','kept'): bad('bad plantable')
        if t['plantable']=='kept' and 'sizing_study' not in rec: bad("'kept' used but the record has no sizing_study answer")
        # Nothing is planted in a test from a record that is not evidence of a pattern, so the
        # sizing study's answer is not carried over for one (brief, `plantable`).
        if 'pattern_evidence' not in r and t['plantable']!='no': bad('a record without the role pattern_evidence is not plantable')
        if t['changed_since_source'] not in('yes','no'): bad('bad changed_since_source')
        if 'other' in r and not t['note'].strip(): bad("role 'other' needs a note")
        if rec.get('cleanup_flags') and not t['cleanup'].strip(): bad('record has cleanup flags but cleanup is empty')
    return E
def pattern_ids():
    with open(os.path.join(IDX,'existing_patterns.json'),encoding='utf-8') as f:
        return {p['id'] for p in json.load(f)['patterns']}
def main():
    if len(sys.argv)!=3: sys.exit(__doc__)
    batch=json.load(open(sys.argv[1],encoding='utf-8'))
    lines=[l for l in open(sys.argv[2],encoding='utf-8').read().split('\n') if l.strip()]
    E=check(batch,lines,pattern_ids())
    for e in E[:60]: print(e)
    print('%d records, %d problems'%(len(batch),len(E)));return 1 if E else 0
if __name__=='__main__': sys.exit(main())
