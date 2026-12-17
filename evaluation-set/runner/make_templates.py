import os
import json,sys
sys.path.insert(0,'.');from demo_prompts import *
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','trial-2026-11-12','runs')+'/bill01/';blocks=to_blocks(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','trial-2026-11-12','items')+'/bill01.txt').read())
def rd(s): return open(R+s).read()
def sub(t,old,ph):
    n=t.count(old); assert n==1,(ph,n); return t.replace(old,ph)
P=rd('plain.prompt.txt'); body='\n'.join(b['text'] for b in blocks); assert P.endswith(body); open('prompts/plain.txt','w').write(P[:-len(body)])
t=sub(rd('p1.prompt.txt'),numbered(blocks),'{{MEASURE}}'); open('prompts/p1.txt','w').write(t)
R1=parse_json(rd('p1.answer.txt'))
t=rd('p2.prompt.txt')
t=sub(t,'MEASURE:\n'+numbered(blocks)+'\n\nCLASSIFICATION','MEASURE:\n{{MEASURE}}\n\nCLASSIFICATION')
t=sub(t,'CLASSIFICATION: '+js(R1.get('cls') or offline_cls(blocks)),'CLASSIFICATION: {{CLS}}')
pp={k:R1[k] for k in('purpose','promises') if k in R1}
t=sub(t,'PURPOSE AND PROMISES: '+js(pp),'PURPOSE AND PROMISES: {{PURPOSE}}')
t=sub(t,'STAKEHOLDERS: '+js(R1.get('stake') or []),'STAKEHOLDERS: {{STAKE}}')
t=sub(t,'YOUR EARLIER QUESTIONS AND ANSWERS: '+js(R1.get('questions') or []),'YOUR EARLIER QUESTIONS AND ANSWERS: {{QUESTIONS}}')
t=sub(t,'Conflicts identified in the first pass: '+js(R1.get('conflicts') or []),'Conflicts identified in the first pass: {{CONFLICTS}}')
open('prompts/p2.txt','w').write(t)
R2=parse_json(rd('p2.answer.txt')).get('findings',[])
t=rd('pm.prompt.txt')
t=sub(t,numbered(blocks),'{{MEASURE}}')
t=sub(t,js([clean({'title':f.get('title',MISSING),'quote':f.get('quote',MISSING)}) for f in R2]),'{{MADE}}')
t=sub(t,rd('plain.answer.txt')[:30000],'{{PLAIN}}')
open('prompts/pm.txt','w').write(t)
R2m=merge(R2,parse_json(rd('pm.answer.txt')))
t=rd('p3.prompt.txt'); t=sub(t,numbered(blocks),'{{MEASURE}}')
fs=[clean({'id':f.get('id',MISSING),'title':f.get('title',MISSING),'quote':f.get('quote',MISSING),'where':f.get('where',MISSING),'kind':f.get('kind',MISSING),'sev':f.get('sev',MISSING),'claim':f.get('tech') or f.get('plain',MISSING)}) for f in R2m]
t=sub(t,js(fs),'{{FINDINGS}}'); open('prompts/p3.txt','w').write(t)
print('templates written')
