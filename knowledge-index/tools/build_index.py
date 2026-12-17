#!/usr/bin/env python3
"""Build the legislative red-team knowledge index from verified extraction records.

Inputs (paths relative to the repository root):
  FINAL_DIR/<SOURCE_KEY>.records.jsonl          records after the final cleanup, written by
                                                knowledge-index/tools/finalize_records.py
                                                (default build/index-final, not committed)
  enrichment/verify/<SOURCE_KEY>.verdicts.jsonl checker verdict per original record
  sources/source-registry.json                  source registry with scope tier
Outputs (OUT, default knowledge-index/):
  records.jsonl, sources.json, families.json, workflow.json, manifest.json

Do not run this file directly. Run knowledge-index/tools/rebuild.py, which runs the final
cleanup first and then this build:
  python3 knowledge-index/tools/rebuild.py --check    rebuild in a scratch folder and compare
  python3 knowledge-index/tools/rebuild.py --write    rebuild and overwrite knowledge-index/
"""
import json,glob,os,re,hashlib,collections,datetime,sys
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT=os.path.join(ROOT,'knowledge-index')
FINAL_DIR=os.path.join(ROOT,'build','index-final')
VERIFY_DIR=os.path.join(ROOT,'enrichment','verify')
REGISTRY=os.path.join(ROOT,'sources','source-registry.json')
SCHEMA_VERSION='1.0.0'
TYPES=['drafting_principle','loophole','red_flag','best_practice','method_or_lens','interpretive_rule','procedural_constraint','empirical_finding','conflict']
FAMILIES=['obligation','definitions','evidence','actors','timing','exceptions','enforcement','money','delegation','information','interaction','constitutional','symbolic','market','process','mechanics','response','design','conflict']
TIER={'A':'federal_authority','B':'us_scholarship','C':'state_transferable_only','D':'out_of_scope','E':'course_map'}
def aslist(v):
    if v is None or v=='': return []
    if isinstance(v,list): return [x if isinstance(x,(str,dict)) else json.dumps(x,ensure_ascii=False) for x in v]
    return [v]
def asstr(v):
    if v is None: return ''
    if isinstance(v,str): return v.strip()
    if isinstance(v,list): return '\n'.join(asstr(x) for x in v)
    return json.dumps(v,ensure_ascii=False)
def applic(v):
    s=asstr(v) if not isinstance(v,dict) else json.dumps(v,ensure_ascii=False)
    lv='direct' if re.match(r'\W*direct',s,re.I) else 'transferable' if re.match(r'\W*transferable',s,re.I) else 'unclassified'
    if isinstance(v,dict):
        lv=str(v.get('level') or v.get('applicability') or lv).lower(); s=asstr(v.get('reason') or v.get('why') or v.get('explanation') or s)
    return {'level':lv if lv in('direct','transferable') else 'unclassified','reason':re.sub(r'^\W*(direct|transferable)\W*','',s,flags=re.I).strip()}
def family(v):
    s=asstr(v).strip().lower()
    if s in FAMILIES: return {'existing':s,'proposed_new':''}
    m=re.match(r'new\W+(.*)',s)
    if m: return {'existing':'','proposed_new':m.group(1).strip()}
    for f in FAMILIES:
        if s.startswith(f): return {'existing':f,'proposed_new':''}
    return {'existing':'','proposed_new':s}
# routing of a record to analysis stages (deterministic, by family then type)
STAGES=[
 ('S01_intake','Intake and classification','Identify measure type, chamber, what law it amends, committees of referral, whether it authorizes or appropriates.'),
 ('S02_structure','Structure and drafting mechanics','Organization, numbering, amendatory form, cross-references, short titles, findings and purposes, style conventions.'),
 ('S03_definitions','Definitions and terms','Defined terms, undefined key terms, means versus includes, consistency of usage.'),
 ('S04_operative','Operative provisions','Who must or may do what, to whom, when; exceptions, conditions, deadlines, effective dates, transition and savings.'),
 ('S05_money','Money','Authorizations, appropriations, availability, purpose, time and amount limits, budget and scoring constraints.'),
 ('S06_delegation_enforcement','Delegation, administration and enforcement','Rulemaking grants, agency discretion, reporting, penalties, remedies, judicial review, oversight.'),
 ('S07_interpretation','Interpretation forecast','How courts and agencies will read the text: canons, presumptions, clear statement rules, legislative history, deference.'),
 ('S08_interaction','Interaction with existing law','Conflicts, implied repeal, preemption, codification, constitutional constraints.'),
 ('S09_adversarial','Adversarial review','Loopholes, avoidance, arbitrage, capture, conflicts of interest, gaming by regulated parties and by implementers.'),
 ('S10_process','Process and political context','How the text was produced, procedural vehicle, empirical realities of congressional drafting.'),
 ('S11_remedy','Remedies and amendments','Standard fixes and model language for each finding.'),
]
FAM_STAGE={'mechanics':'S02_structure','symbolic':'S02_structure','design':'S02_structure','definitions':'S03_definitions','obligation':'S04_operative','actors':'S04_operative','timing':'S04_operative','exceptions':'S04_operative','money':'S05_money','delegation':'S06_delegation_enforcement','enforcement':'S06_delegation_enforcement','information':'S06_delegation_enforcement','evidence':'S06_delegation_enforcement','interaction':'S08_interaction','constitutional':'S08_interaction','market':'S09_adversarial','conflict':'S09_adversarial','response':'S09_adversarial','process':'S10_process'}
TYPE_STAGE={'interpretive_rule':'S07_interpretation','loophole':'S09_adversarial','red_flag':'S09_adversarial','empirical_finding':'S10_process','procedural_constraint':'S10_process'}
def stages(rec):
    s=[]
    f=rec['family']['existing']
    if f in FAM_STAGE: s.append(FAM_STAGE[f])
    if rec['type'] in TYPE_STAGE and TYPE_STAGE[rec['type']] not in s: s.append(TYPE_STAGE[rec['type']])
    if rec['source']['fix'] or rec['reader']['fix']:
        if 'S11_remedy' not in s: s.append('S11_remedy')
    return s or ['S02_structure']
def main():
    tri={os.path.basename(r['text']):r for r in json.load(open(REGISTRY))}
    verd={}
    for f in sorted(glob.glob(os.path.join(VERIFY_DIR,'*.verdicts.jsonl'))):
        for l in open(f):
            if l.strip():
                try: v=json.loads(l); verd[v['rec_id']]=v['verdict']
                except Exception: pass
    recs=[];srcs={};seen=set()
    for f in sorted(glob.glob(os.path.join(FINAL_DIR,'*.records.jsonl'))):
        for l in open(f):
            if not l.strip(): continue
            r=json.loads(l); rid=r['rec_id']
            if rid in seen: continue
            seen.add(rid)
            sf=r.get('source_file',''); t=tri.get(sf,{})
            sid=re.sub(r'\.txt$','',sf)
            if sid not in srcs:
                srcs[sid]={'source_id':sid,'title':t.get('title',sid),'category':t.get('category',''),'jurisdiction':t.get('jurisdiction',''),'scope_tier':TIER.get(t.get('tier',''),'unknown'),'pages':t.get('pages'),'source_url':t.get('source_url',''),'original_file':t.get('file',''),'text_file':t.get('text',''),'record_count':0}
            srcs[sid]['record_count']+=1
            typ=asstr(r.get('type')).lower(); typ=typ if typ in TYPES else 'drafting_principle' if not typ else typ
            rec={'schema_version':SCHEMA_VERSION,'record_id':rid,'source_id':sid,'locator':asstr(r.get('locator')),'type':typ,'title':asstr(r.get('title')),
              'family':family(r.get('family_guess')),
              'source':{'statement':asstr(r.get('source_statement')),'rationale':asstr(r.get('source_rationale')),'examples':aslist(r.get('source_examples')),'exceptions':aslist(r.get('source_exceptions')),'cues':aslist(r.get('source_cues')),'fix':asstr(r.get('source_fix')),'authorities':aslist(r.get('source_authorities')),'failure_mode':asstr(r.get('exploit')),'quotes':aslist(r.get('quotes')),'pdf_transcriptions':r.get('pdf_transcriptions') or []},
              'reader':{'cues':aslist(r.get('extractor_cues')),'questions':aslist(r.get('extractor_questions')),'trigger':asstr(r.get('extractor_trigger')),'fix':asstr(r.get('extractor_fix')),'paraphrased_examples':aslist(r.get('extractor_examples_paraphrased')),'note':asstr(r.get('extractor_note'))},
              'federal_applicability':applic(r.get('federal_applicability')),'currency_flag':asstr(r.get('currency_flag')),
              'verification':{'status':asstr(r.get('verification')) or 'unverified','checker_verdict_on_original':verd.get(rid,''),'quotes_string_matched':True}}
            rec['stages']=stages(rec)
            recs.append(rec)
    with open(os.path.join(OUT,'records.jsonl'),'w') as f:
        for r in recs: f.write(json.dumps(r,ensure_ascii=False)+'\n')
    json.dump(sorted(srcs.values(),key=lambda s:s['source_id']),open(os.path.join(OUT,'sources.json'),'w'),indent=1,ensure_ascii=False)
    newf=collections.Counter(r['family']['proposed_new'] for r in recs if r['family']['proposed_new'])
    json.dump({'existing':FAMILIES,'proposed_new':[{'name':k,'records':v} for k,v in newf.most_common()]},open(os.path.join(OUT,'families.json'),'w'),indent=1,ensure_ascii=False)
    json.dump({'schema_version':SCHEMA_VERSION,'stages':[{'stage_id':a,'name':b,'purpose':c,'record_count':sum(1 for r in recs if a in r['stages'])} for a,b,c in STAGES],'routing':{'by_family':FAM_STAGE,'by_type':TYPE_STAGE,'rule':'A record runs at the stage of its family, plus the stage of its type when that differs, plus S11_remedy when it carries a fix.'}},open(os.path.join(OUT,'workflow.json'),'w'),indent=1)
    sha=hashlib.sha256(open(os.path.join(OUT,'records.jsonl'),'rb').read()).hexdigest()
    man={'schema_version':SCHEMA_VERSION,'built_utc':datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),'records':len(recs),'sources':len(srcs),'records_sha256':sha,
      'by_type':dict(collections.Counter(r['type'] for r in recs)),'by_family':dict(collections.Counter(r['family']['existing'] or 'proposed_new' for r in recs)),
      'by_verification_status':dict(collections.Counter(r['verification']['status'] for r in recs)),'by_scope_tier':dict(collections.Counter(srcs[r['source_id']]['scope_tier'] for r in recs)),
      'by_federal_applicability':dict(collections.Counter(r['federal_applicability']['level'] for r in recs)),'with_currency_flag':sum(1 for r in recs if r['currency_flag'])}
    json.dump(man,open(os.path.join(OUT,'manifest.json'),'w'),indent=1)
    print(json.dumps(man,indent=1))
if __name__=='__main__': main()
