import os
import sys;sys.path.insert(0,'.');from demo_prompts import *
ok=0;bad=0
for i in range(1,8):
    b='bill%02d'%i;R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','trial-2026-11-12','runs')+'/%s/'%b;rd=lambda s:open(R+s).read()
    blocks=to_blocks(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','trial-2026-11-12','items')+'/%s.txt'%b).read())
    R1=parse_json(rd('p1.answer.txt'));R2=parse_json(rd('p2.answer.txt')).get('findings',[]);R2m=merge(R2,parse_json(rd('pm.answer.txt')))
    for name,got in [('plain',p_plain(blocks)),('p1',p_p1(blocks)),('p2',p_p2(blocks,R1)),('pm',p_pm(blocks,R2,rd('plain.answer.txt'))),('p3',p_p3(blocks,R2m))]:
        want=rd(name+'.prompt.txt')
        if got==want: ok+=1
        else:
            bad+=1;k=next(j for j in range(min(len(got),len(want))) if got[j]!=want[j]) if got[:min(len(got),len(want))]!=want[:min(len(got),len(want))] else min(len(got),len(want))
            print(b,name,'DIFF at',k,repr(want[k-60:k+60]),'||',repr(got[k-60:k+60]))
print('match',ok,'mismatch',bad)
