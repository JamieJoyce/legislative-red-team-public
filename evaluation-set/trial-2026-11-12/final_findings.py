# Reproduce the page's own filter (template.html, after pass 3) to get the findings a user would see.
import json,sys,os,re
def load(p):
    t=open(p).read().strip(); t=re.sub(r'^```(json)?','',t); t=re.sub(r'```$','',t); return json.loads(t[t.index('{'):t.rindex('}')+1])
def final(d,blocks):
    R2=load(d+'/p2.answer.txt').get('findings',[])
    if os.path.exists(d+'/pm.answer.txt'):
        for i,f in enumerate(load(d+'/pm.answer.txt').get('findings',[])): f['id']='P%d'%(i+1); f['from']='plain'; R2.append(f)
    V={v.get('id'):v for v in (load(d+'/p3.answer.txt').get('verdicts',[]) if os.path.exists(d+'/p3.answer.txt') else [])}
    SEVD={'critical':'significant','significant':'minor','minor':'minor'}; kept=[];drop={'skeptic':0,'no_use':0,'unanchored':0}
    for i,f in enumerate(R2):
        if not f or not f.get('title'): continue
        v=V.get(f.get('id'))
        if v and v.get('verdict')=='drop': drop['skeptic']+=1; continue
        kind=f.get('kind','risk'); use=f.get('use') or ''
        if kind!='notice' and (not use or re.match(r'^(none|n/a|not applicable)',use,re.I)):
            if kind!='defect': drop['no_use']+=1; continue
        sev=f.get('sev','minor')
        if v and v.get('verdict')=='downgrade': sev=SEVD.get(sev,'minor')
        det=f.get('det','word'); q=f.get('quote')
        if q and det not in('absence','external') and not any(q in b for b in blocks): drop['unanchored']+=1; continue
        kept.append({'id':f.get('id'),'from':f.get('from','method'),'kind':kind,'sev':sev,'title':f.get('title'),'quote':q,'where':f.get('where',''),'plain':f.get('plain',''),'tech':f.get('tech',''),'use':use,'skeptic':(v or {}).get('verdict','')})
    return kept,drop,R2
if __name__=='__main__':
    d=sys.argv[1]; blocks=[l for l in open(sys.argv[2]).read().split('\n') if l.strip()]
    k,dr,R2=final(d,blocks); print(json.dumps({'final':k,'dropped':dr,'pass2_count':len(R2)},indent=1))
