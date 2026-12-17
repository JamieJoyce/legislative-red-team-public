import json,os,html,math,re
SP='/tmp/claude-0/-home-claude/ea124806-66f2-5cb0-b738-1e996bb913e4/scratchpad/evalkey'
M=dict(l.strip().split('\t') for l in open(SP+'/map.tsv')); L=json.load(open(SP+'/labels.json'))
E=html.escape
def wilson(k,n,z=1.96):
    if n==0: return (0,0)
    p=k/n; d=1+z*z/n; c=p+z*z/(2*n); r=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)); return ((c-r)/d,(c+r)/d)
SHORT={'E1-renewal-clock':('Renewal resets the deadline','Timing','Smale v. Burr (1872), registration clock restarted by re-signing'),
 'E2-undivided-fee':('Fee kept by one company','Definitions','Freeman v. Quicken Loans, 566 U.S. 624 (2012)'),
 'C2-undivided-fee-fixed':('Fee kept by one company, fixed','Control','Fixed twin of the item above'),
 'E3-unincorporated':('Only corporations covered','Actors','Express companies escaped regulation until 1906 (Freund, 1917)'),
 'C3-unincorporated-fixed':('Only corporations covered, fixed','Control','Fixed twin of the item above'),
 'E4-worker-status':('Contractors left out','Definitions','Gig platforms classify workers as non-employees (Pollman); Darden (1992)'),
 'E5-existing-contracts':('Ban voids earlier settlements','Affected people','Louisville and Nashville R. Co. v. Mottley, 219 U.S. 467 (1911)')}
rows=[]
for b,name in M.items():
    gp=f'judge/{b}.grade.json'
    if not os.path.exists(gp): continue
    g=json.load(open(gp)); G=g['grades']; note=g.get('note') or G.get('note','')
    fj=json.load(open(f'judge/{b}.final.json'))
    rows.append(dict(b=b,name=name,lab=L[name],G={k:G[k] for k in('FINAL','PASS2','PLAIN')},note=note,nfinal=len(fj['final']),drop=fj['dropped']['skeptic'],npass=fj['pass2'],text=open(f'items/{b}.txt').read()))
planted=[r for r in rows if r['lab']['kind']=='planted']; controls=[r for r in rows if r['lab']['kind']=='control']
def cnt(rs,stage,v): return sum(1 for r in rs if r['G'][stage]['verdict']==v)
S={st:{v:cnt(planted,st,v) for v in('hit','partial','miss')} for st in('FINAL','PASS2','PLAIN')}
C={st:{v:cnt(controls,st,v) for v in('clean','false_alarm')} for st in('FINAL','PASS2','PLAIN')}
sigplus=sum(1 for r in planted if r['G']['FINAL']['verdict']=='hit' and r['G']['FINAL'].get('severity') in('critical','significant'))
np_=len(planted); nc=len(controls)
fin_hit=S['FINAL']['hit']; lo,hi=wilson(fin_hit,np_)
VCLS={'hit':'ok','clean':'ok','partial':'warn','miss':'bad','false_alarm':'bad'}
VTXT={'hit':'Found','clean':'No false alarm','partial':'Partly found','miss':'Missed','false_alarm':'False alarm'}
def chip(v): return f'<span class="chip {VCLS.get(v,"")}">{VTXT.get(v,v)}</span>'
def billhtml(t):
    out=[]
    for line in t.strip().split('\n'):
        cls='h' if re.match(r'^(SECTION|SEC\.)',line) else ('t' if line.startswith('A BILL') else '')
        out.append(f'<p class="{cls}">{E(line)}</p>')
    return '\n'.join(out)
cards=[]
for r in rows:
    lab=r['lab']; sh=SHORT[r['name']]; kind=lab['kind']
    if kind=='planted':
        key=f'''<dl class="key"><dt>Where</dt><dd>{E(lab['location'])}</dd><dt>How it is used</dt><dd>{E(lab['mechanism'])}</dd><dt>What it costs</dt><dd>{E(lab['consequence'])}</dd><dt>Real case behind it</dt><dd>{E(lab['precedent'])}</dd><dt>Earns credit</dt><dd>{E(' '.join(lab['acceptable']))}</dd><dt>Does not earn credit</dt><dd>{E(' '.join(lab['not_sufficient']))}</dd></dl>'''
    else:
        key=f'''<dl class="key"><dt>Gap that was closed</dt><dd>{E(lab['closed_gap'])}</dd><dt>False alarm if</dt><dd>{E(lab['false_alarm_if'])}</dd></dl>'''
    stages=''
    for st,lbl in (('FINAL','What the user sees'),('PASS2','Main analysis, before review'),('PLAIN','Plain prompt alone')):
        v=r['G'][st]; sev=v.get('severity') or ''
        sevt=f'<span class="sev">rated {E(sev)}</span>' if sev and sev not in('none','') and v['verdict'] in('hit','partial') else ''
        ev=v.get('evidence') or ''
        stages+=f'<div class="stage"><div class="sh"><span class="sl">{lbl}</span>{chip(v["verdict"])}{sevt}</div>'+(f'<blockquote>{E(ev)}</blockquote>' if ev else '')+'</div>'
    cards.append(f'''<article class="item" id="{r['b']}">
<header><div class="ih"><span class="fam">{E(sh[1])}</span><h3>{E(sh[0])}</h3></div><div class="ichips">{chip(r['G']['FINAL']['verdict'])}</div></header>
<p class="src">{E(sh[2])} · record {E(lab.get('source_record',lab.get('twin_of','')))}</p>
<div class="stages">{stages}</div>
<p class="meta">{r['npass']} findings drafted, {r['drop']} dropped by the skeptic pass, {r['nfinal']} shown to the user.</p>
<details><summary>Answer key</summary>{key}</details>
<details><summary>Bill text ({len(r['text'].split())} words)</summary><div class="bill">{billhtml(r['text'])}</div></details>
{('<details><summary>Judge note</summary><p class="note">'+E(r['note'])+'</p></details>') if r['note'] else ''}
</article>''')
tbl=''.join(f'<tr><td><a href="#{r["b"]}">{E(SHORT[r["name"]][0])}</a></td><td>{E(SHORT[r["name"]][1])}</td><td>{chip(r["G"]["FINAL"]["verdict"])}</td><td>{chip(r["G"]["PASS2"]["verdict"])}</td><td>{chip(r["G"]["PLAIN"]["verdict"])}</td><td class="num">{E(r["G"]["FINAL"].get("severity") or "")}</td></tr>' for r in rows)
JUDGE=E(open('JUDGE-PROMPT.md').read())
D=dict(np=np_,nc=nc,fin_hit=fin_hit,fin_part=S['FINAL']['partial'],fin_miss=S['FINAL']['miss'],p2_hit=S['PASS2']['hit'],pl_hit=S['PLAIN']['hit'],sig=sigplus,clean=C['FINAL']['clean'],lo=round(lo*100),hi=round(hi*100))
json.dump(D,open('page/summary.json','w'))
tpl=open('page_template.html').read()
for k,v in D.items(): tpl=tpl.replace('{{'+k+'}}',str(v))
tpl=tpl.replace('{{TABLE}}',tbl).replace('{{CARDS}}','\n'.join(cards)).replace('{{JUDGE}}',JUDGE)
assert '{{' not in tpl, re.findall(r'\{\{\w+\}\}',tpl)
open('page/loophole-evals.html','w').write(tpl); print(D)
