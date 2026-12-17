#!/usr/bin/env python3
"""Final cleanup of the corrected extraction records, before the index is built.

This is the logic of enrichment/finalize.py (kept there unchanged as the historical script),
with the folders passed in instead of assumed. It changes nothing about what the cleanup does:

1. A source cue or source example that is not found word for word in the source text is moved
   to the reader fields, so the source fields hold only the source's own words.
2. A source fix that starts with "implied" or "not stated" is moved to the reader fix.
3. Placeholder strings such as "None" and "N/A" are blanked.
4. A quote that does not match the source text exactly is removed, with a note on the record.
5. Records whose fields hold the wrong kind of content are listed as audit flags. Nothing
   flagged is deleted. The flags are resolved in milestone M0, step 6 of docs/roadmap.md.

Called by knowledge-index/tools/rebuild.py. It can also be imported and called directly.
"""
import json,glob,os,re,collections

FAMS=set('obligation definitions evidence actors timing exceptions enforcement money delegation information interaction constitutional symbolic market process mechanics response design conflict'.split())
PLACEHOLDERS=('none','n/a','na','not applicable','none given','none stated')

def n2(s): return re.sub(r'[^a-z0-9]+','',s.lower())

def finalize(keys,records_dir,fixed_dir,text_dir,final_dir,log=print):
    """Write final_dir/<key>.records.jsonl for each key. Return (counts, audit_flags).

    keys: source keys, for example 'HOLC22p1'. One fixed/<key>.records.jsonl exists for each.
    records_dir: the readers' original records (enrichment/records).
    fixed_dir: the corrected records (enrichment/fixed).
    text_dir: the extracted source text, one subfolder per category (sources/text).
    final_dir: where the cleaned records are written. Created if missing.
    """
    os.makedirs(final_dir,exist_ok=True)
    T=collections.Counter();AUD=[]
    for k in keys:
        O={}
        for l in open(os.path.join(records_dir,k+'.records.jsonl'),encoding='utf-8'):
            if l.strip():
                o=json.loads(l);O[o['rec_id']]=o
        F=[json.loads(l) for l in open(os.path.join(fixed_dir,k+'.records.jsonl'),encoding='utf-8') if l.strip()]
        hits=glob.glob(os.path.join(glob.escape(text_dir),'*',glob.escape(F[0]['source_file'])))
        if not hits: raise SystemExit('source text not found for '+k+': '+F[0]['source_file'])
        S=n2(open(hits[0],encoding='utf-8').read())
        out=[]
        for r in F:
            for fld,dst in(('source_cues','extractor_cues'),('source_examples','extractor_examples_paraphrased')):
                keep=[];mv=[]
                for v in r.get(fld) or []:
                    s=v if isinstance(v,str) else json.dumps(v,ensure_ascii=False)
                    (keep if n2(s) in S else mv).append(v)
                if mv:
                    r[fld]=keep; r[dst]=(r.get(dst) or [])+mv; T['moved_'+fld]+=len(mv)
            sf=str(r.get('source_fix') or '')
            if re.match(r'\s*(implied|not stated)',sf,re.I):
                r['extractor_fix']=((r.get('extractor_fix') or '')+' '+re.sub(r'^\s*(implied|not stated)[\s:.,;-]*','',sf,flags=re.I)).strip(); r['source_fix']=''; T['implied_fix_moved']+=1
            for f in ('extractor_fix','source_fix','exploit','extractor_note','extractor_trigger','currency_flag','source_rationale'):
                if isinstance(r.get(f),str) and r[f].strip().lower().rstrip('.') in PLACEHOLDERS: r[f]=''; T['placeholder_blanked']+=1
            fam=str(r.get('family_guess') or '').strip()
            if fam and fam not in FAMS and not fam.startswith('new:'): AUD.append((r['rec_id'],'family_guess',fam[:80]))
            if str(r.get('exploit') or '').strip() and str(r.get('type') or '') not in ('loophole','red_flag'): AUD.append((r['rec_id'],'exploit_on_non_loophole',str(r.get('type'))[:40]))
            for qx in r.get('extractor_questions') or []:
                if isinstance(qx,str) and not qx.rstrip().endswith('?'): AUD.append((r['rec_id'],'extractor_questions',qx[:80])); break
            for f in ('extractor_cues','source_cues','quotes','source_examples'):
                if f in r and not isinstance(r[f],list): AUD.append((r['rec_id'],f,'not a list'))
            bq=[q for q in r.get('quotes') or [] if n2(q) not in S]
            if bq: T['bad_quotes']+=len(bq); r['quotes']=[q for q in r['quotes'] if q not in bq]; r['extractor_note']=(str(r.get('extractor_note') or '')+' Quote removed at final check because it did not match the source text exactly.').strip()
            if not r.get('quotes') and not r.get('pdf_transcriptions'): T['no_quote']+=1; r['verification']='needs_review_no_quote'
            o=O.get(r['rec_id'])
            if o and len(json.dumps(r))<0.85*len(json.dumps(o)): T['shrunk']+=1
            out.append(r)
        with open(os.path.join(final_dir,k+'.records.jsonl'),'w',encoding='utf-8') as f:
            f.write(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in out))
        T['records']+=len(out)
    T['audit_flags']=len(AUD)
    return dict(T),AUD
