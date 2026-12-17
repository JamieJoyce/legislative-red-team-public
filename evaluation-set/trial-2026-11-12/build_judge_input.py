import json,sys,os
sys.path.insert(0,os.path.dirname(__file__)); from final_findings import final,load
SP='/tmp/claude-0/-home-claude/ea124806-66f2-5cb0-b738-1e996bb913e4/scratchpad/evalkey'
M=dict(l.strip().split('\t') for l in open(SP+'/map.tsv')); L=json.load(open(SP+'/labels.json'))
os.makedirs('judge',exist_ok=True)
for b,name in M.items():
    d='runs/'+b
    if not os.path.exists(d+'/p3.answer.txt'): continue
    text=open('items/%s.txt'%b).read(); blocks=[l for l in text.split('\n') if l.strip()]
    k,dr,R2=final(d,blocks)
    p2=[{'id':f.get('id'),'sev':f.get('sev'),'kind':f.get('kind'),'title':f.get('title'),'quote':f.get('quote'),'plain':f.get('plain'),'tech':f.get('tech'),'use':f.get('use')} for f in load(d+'/p2.answer.txt').get('findings',[])]
    fin=[{x:f[x] for x in ('id','sev','kind','title','quote','plain','tech','use')} for f in k]
    s="BILL:\n"+text+"\n\nANSWER KEY:\n"+json.dumps(L[name],indent=1)+"\n\nOUTPUTS:\n\nFINAL ("+str(len(fin))+" findings):\n"+json.dumps(fin,indent=1)+"\n\nPASS2 ("+str(len(p2))+" findings):\n"+json.dumps(p2,indent=1)+"\n\nPLAIN:\n"+open(d+'/plain.answer.txt').read()
    open('judge/%s.input.txt'%b,'w').write(open('JUDGE-PROMPT.md').read()+"\n\nITEM ID: "+b+"\n\n"+s)
    json.dump({'final':k,'dropped':dr,'pass2':len(R2)},open('judge/%s.final.json'%b,'w'),indent=1)
    print(b,name,'final',len(k),'dropped',dr,'pass2+pm',len(R2))
