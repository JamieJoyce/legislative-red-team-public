"""Builds the demo pipeline's prompts from editable templates in prompts/, and filters findings the way the page does.
The templates were captured from the live page (template.html) and are verified byte-for-byte by verify_port.py."""
import json,re,os
HERE=os.path.dirname(os.path.abspath(__file__))
def T(name,variant=None):
    p=os.path.join(HERE,'prompts',(variant+'/' if variant else '')+name+'.txt')
    if variant and not os.path.exists(p): p=os.path.join(HERE,'prompts',name+'.txt')
    return open(p,encoding='utf8').read()
def js(x): return json.dumps(x,separators=(',',':'),ensure_ascii=False)
MISSING=object()
def clean(d): return {k:v for k,v in d.items() if v is not MISSING}
# ---- port of toBlocks() from template.html
START=re.compile(r'^\s*"?(SEC(TION)?\.? ?\d|Sec\. ?\d|\([a-zA-Z0-9]{1,5}\)|Whereas|Resolved|A BILL|AN ACT|RESOLUTION|Be it enacted)')
def to_blocks(raw):
    raw=raw.replace('\r','');raw=re.sub(r"``|''",'"',raw);raw=re.sub('[‘’]',"'",raw);raw=re.sub('[“”]','"',raw);raw=re.sub(r'<<NOTE:[^>]*>>','',raw)
    out=[];cur=None;blank=True
    for l in raw.split('\n'):
        t=l.strip()
        if not t or re.match(r'^\[\[Page|^_{5,}|^<all>|^<DOC>',t): blank=True;continue
        if START.match(t) or (blank and cur is None): cur={'text':t};out.append(cur)
        elif cur is not None: cur['text']+=('' if (cur['text'].endswith('-') and not cur['text'].endswith('--')) else ' ')+t
        else: cur={'text':t};out.append(cur)
        blank=False
    for i,b in enumerate(out): b['id']='b%d'%(i+1); b['text']=re.sub(r'\s+',' ',b['text'])
    return out[:1200]
def offline_cls(blocks):
    head=' '.join(b['text'] for b in blocks[:6]);all_=' '.join(b['text'] for b in blocks)
    c={"vehicle":"Bill","function":"Freestanding measure","stage":"As provided","force":"binding-if-enacted","banner":"If enacted, this would be binding law.","checks":"All families run."}
    if re.search(r'sense of the (House|Senate|Congress)',all_,re.I) and 'Resolved' in all_:
        c.update(function="Sense-of resolution",force="none",vehicle="Concurrent resolution" if re.search('concurrent',head,re.I) else "Simple resolution",banner="This states an opinion. It does not change the law, direct any agency or spend any money.",checks="Enforcement, funding and loophole checks are switched off.")
    elif re.match(r'^.{0,400}Resolved,',all_,re.S) and 'Be it enacted' not in all_:
        c.update(vehicle="Resolution",function="Resolution",force="internal",banner="This is a resolution. Unless it is a joint resolution that is enacted, it is not law.")
    else:
        am=len(re.findall('is amended',all_))
        if am>=1: c['function']="Amendatory bill"
        if re.search('authorized to be appropriated',all_,re.I): c['function']+=" with an authorization of appropriations"
        if am>=1: c['banner']="If enacted, this would change existing law."
    return c
def numbered(blocks): return '\n'.join('[%s] %s'%(b['id'],b['text']) for b in blocks)
# ---- prompts
def p_plain(blocks,v=None): return T('plain',v)+'\n'.join(b['text'] for b in blocks)
def p_p1(blocks,v=None): return T('p1',v).replace('{{MEASURE}}',numbered(blocks))
def p_p2(blocks,R1,v=None):
    pp={};
    if R1.get('purpose') is not None: pp['purpose']=R1['purpose']
    if R1.get('promises') is not None: pp['promises']=R1['promises']
    return (T('p2',v).replace('{{MEASURE}}',numbered(blocks)).replace('{{CLS}}',js(R1.get('cls') or offline_cls(blocks)))
        .replace('{{PURPOSE}}',js(pp)).replace('{{STAKE}}',js(R1.get('stake') or [])).replace('{{QUESTIONS}}',js(R1.get('questions') or []))
        .replace('{{CONFLICTS}}',js(R1.get('conflicts') or [])))
def p_pm(blocks,R2,plain_text,v=None):
    made=[clean({'title':f.get('title',MISSING),'quote':f.get('quote',MISSING)}) for f in R2]
    return T('pm',v).replace('{{MEASURE}}',numbered(blocks)).replace('{{MADE}}',js(made)).replace('{{PLAIN}}',plain_text[:30000])
def p_p3(blocks,R2,v=None):
    fs=[clean({'id':f.get('id',MISSING),'title':f.get('title',MISSING),'quote':f.get('quote',MISSING),'where':f.get('where',MISSING),'kind':f.get('kind',MISSING),'sev':f.get('sev',MISSING),'claim':f.get('tech') or f.get('plain',MISSING)}) for f in R2]
    return T('p3',v).replace('{{MEASURE}}',numbered(blocks)).replace('{{FINDINGS}}',js(fs))
def parse_json(t):
    t=t.strip();t=re.sub(r'^```(json)?','',t);t=re.sub(r'```$','',t);return json.loads(t[t.index('{'):t.rindex('}')+1])
def merge(R2,pm_json):
    R=[dict(f) for f in R2]
    for i,f in enumerate((pm_json or {}).get('findings',[])): f=dict(f);f['id']='P%d'%(i+1);f['from']='plain';f['two']=None;f['am']=[];R.append(f)
    return R
def final(R2,p3_json,blocks):
    V={v.get('id'):v for v in (p3_json or {}).get('verdicts',[])};SEVD={'critical':'significant','significant':'minor','minor':'minor'};kept=[];drop={'skeptic':0,'no_use':0,'unanchored':0}
    for i,f in enumerate(R2):
        if not f or not f.get('title'): continue
        v=V.get(f.get('id'))
        if v and v.get('verdict')=='drop': drop['skeptic']+=1;continue
        kind=f.get('kind') if f.get('kind') in('defect','risk','tradeoff','notice') else 'risk'; use=f.get('use') or ''
        if kind!='notice' and (not use or re.match(r'^(none|n/a|not applicable)',use,re.I)):
            if kind!='defect': drop['no_use']+=1;continue
        sev=f.get('sev') if f.get('sev') in SEVD else 'minor'
        if v and v.get('verdict')=='downgrade': sev=SEVD[sev]
        det=f.get('det','word');q=f.get('quote')
        if q and det not in('absence','external') and not any(q in b['text'] for b in blocks): drop['unanchored']+=1;continue
        kept.append({'id':f.get('id'),'from':f.get('from','method'),'kind':kind,'sev':sev,'title':f.get('title'),'quote':q,'where':f.get('where',''),'plain':f.get('plain',''),'tech':f.get('tech',''),'use':use,'skeptic':(v or {}).get('verdict','')})
    return kept,drop
