#!/usr/bin/env python3
"""Build the standalone demo page from the files in this folder.

  python3 demo/build.py                 write demo/legislative-red-team.html and build/demo-app.js
  python3 demo/build.py DIR             write both files into DIR instead, changing nothing tracked

Run it from any folder. What it does, in order:

  1. For each of the six measures, load the professional analysis, overlay the styled
     professional and plain-language text on it, and check the highlight anchors.
  2. Build the pattern library: the demo's own patterns, the researched additions, the
     generated edits, the styled library text and the conflict-of-interest types.
  3. Put the whole result into template.html in place of __DATA__ and write the page.

Every check along the way adds a line to one list, the style gate. A non-empty gate fails the
build: nothing is written and the exit status is 1. This matters because demo/make_site.py
builds the public site from the same data, so a gate failure here is a gate failure there.

The one place design work happens is template.html. The data files are described in
demo/DEMO-INVENTORY.md.
"""
import copy,json,os,re,subprocess,sys

HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(HERE,'style'))
from flatten import flatten,setpath

MEASURES=['efta','saa','gnd','granite','baaja','dncpledge']
# Measures shown without the writing style gate. The project lead, November 24, 2026, adding
# the DNC Fair Campaign Practices Pledge: "just bypass the style and keep it in the same format
# please ... as how the PDF displays it. Just this once" (D148). Every other measure stays gated.
STYLE_EXEMPT={'dncpledge'}
# Internal ids must never reach a reader: css class names, block ids, numbered placeholders.
INTERNAL_ID=re.compile(r'cls\.|\b[XY]\d+\b|\bblock b\d+|\(b\d{1,3}\)')


def load(*parts):
    return json.load(open(os.path.join(HERE,*parts),encoding='utf-8'))

def exists(*parts):
    return os.path.exists(os.path.join(HERE,*parts))


# ---- 1. the five measures

def styled_text(name,gate):
    """Return (professional, plain) path-to-string maps for one measure, or (None, None).

    Both come from style/<name>.pro.json and style/<name>.plain.json, which hold every
    reader-facing line after the writing style guide was applied. style/lint.py is the gate on
    them: it checks sentence length, reading grade, banned idioms and the rest.
    """
    if not(exists('style',name+'.pro.json') and exists('style',name+'.plain.json')):
        gate.append(name+': no styled text yet')
        return None,None
    if name not in STYLE_EXEMPT:
        r=subprocess.run([sys.executable,os.path.join(HERE,'style','lint.py'),name],capture_output=True,text=True,cwd=HERE)
        if r.returncode!=0: gate.append(name+': '+r.stdout.split('\n')[0])
    pro=load('style',name+'.pro.json');plain=load('style',name+'.plain.json')
    for level,lines in(('pro',pro),('plain',plain)):
        for path,text in lines.items():
            if INTERNAL_ID.search(text): gate.append('%s %s %s: internal id in reader text'%(name,level,path))
    return pro,plain

def anchors(finding):
    """Every highlight anchor of one finding. A finding carries none, one, or a list."""
    a=finding.get('a')
    return [x for x in (a if isinstance(a,list) else [a]) if x]

def check_highlights(name,analysis,blocks,gate):
    """Every highlighted quote must be found in the bill text, and no two may overlap.

    An anchor is {q: the words to highlight, ctx: the surrounding words that locate them}. The
    quote is located inside its context, and the context inside a block of the bill.
    """
    text={b['id']:b['text'] for b in blocks}
    spans=[]
    for f in analysis['findings']:
        for a in anchors(f):
            ctx=a.get('ctx') or a['q']
            hit=[(bid,t.find(ctx)) for bid,t in text.items() if ctx in t]
            if not hit:
                gate.append(name+': anchor not found for '+f['id']);continue
            bid,at=hit[0]
            start=at+(ctx.find(a['q']) if a['q'] in ctx else 0)
            spans.append((bid,start,start+len(a['q']),f['id']))
    spans.sort()
    for i,x in enumerate(spans):
        for y in spans[i+1:]:
            if x[0]==y[0] and y[1]<x[2]: gate.append('%s: overlapping highlights %s and %s'%(name,x[3],y[3]))

def measure(name,gate):
    """One measure: the bill text, the professional analysis and the plain-language copy."""
    analysis=load('analysis',name+'.json');base=flatten(analysis)
    if not exists('style',name+'.pro.json'):
        # No styled text yet, so write the lines out for the styling pass to work from.
        json.dump(base,open(os.path.join(HERE,'style',name+'.flat.json'),'w'),ensure_ascii=False,indent=0)
    pro,plain_lines=styled_text(name,gate)
    plain=None
    if pro is not None:
        plain=copy.deepcopy(analysis)
        for path in base:
            if path in pro: setpath(analysis,path,pro[path])
            if path in plain_lines: setpath(plain,path,plain_lines[path])
        # Findings marked for the professional reader are left out of the plain-language copy.
        plain['findings']=[f for f in plain['findings'] if f.get('aud')!='pro']
    bill=load('texts',name+'.json')
    check_highlights(name,analysis,bill['blocks'],gate)
    return {'text':bill,'analysis':analysis,'pla':plain}


# ---- 2. the pattern library

def add_research_patterns(kb,research):
    """Add the patterns found by the later research pass, marked as candidates."""
    for x in research['patterns']:
        kb['patterns'].append({'id':x['id'],'name':x['name'],'family':x['family'],'detect':x['detect'],'origin':'research','headings':[],'plain':x['plain'],'cues':[],'fix':'','cand':True,'src':x.get('src',''),'url':x.get('url',''),'verified':x.get('verified',True)})

def add_research_sources(rules,research):
    """Add any researched source the rules file does not already list, by name."""
    have={s['n'].lower() for s in rules['src']}
    for x in research['sources']:
        if x['n'].lower() in have: continue
        rules['src'].append({'n':x['n'],'k':x['k'],'u':x.get('u',''),'y':x.get('y',''),'fam':[],'st':x['st']})

def add_standards_and_conflicts(rules,research):
    """Carry over the drafting standards and the places where two standards disagree.

    The Senate drafting manual is not published, so it is marked as not public.
    """
    for x in research['standards']:
        if 'senate' in x['n'].lower() and 'manual' in x['n'].lower(): x['public']=False
    rules['standards']=research['standards'];rules['conflicts']=research['conflicts']

def generated_edits():
    """The edits a model produced for the library, as one id-to-edit map plus the later pass."""
    edits={}
    for f in('gen_a.json','gen_b.json'):
        if exists(f): edits.update(load(f))
    later=load('gen_c.json') if exists('gen_c.json') else {'kb':{},'research':{}}
    return edits,later

def apply_generated_edits(kb,edits,later):
    """Apply the generated edits to the library. Return the ids merged away."""
    byid={p['id']:p for p in kb['patterns']}
    dropped=set()
    for pid,edit in edits.items():
        p=byid.get(pid)
        if not p: continue
        target=edit.get('merge_into')
        if edit['status']=='merge' and target in byid and target!=pid:
            # Two entries for one pattern: the headings move across and the duplicate goes.
            into=byid[target];into.setdefault('headings',[]).extend(p.get('headings',[]))
            if edit.get('ex_ai') and not into.get('ex_ai'): into['ex_ai']=edit['ex_ai']
            dropped.add(pid);continue
        for k in('name','plain','check','fix','ex_ai','ex_other'):
            if edit.get(k): p[k]=edit[k]
        if edit.get('cues') is not None and edit['status']!='merge': p['cues']=edit['cues']
        p['origin']='pack-ai' if edit['status']=='pack' else 'lists'
    for pid,edit in later.get('kb',{}).items():
        p=byid.get(pid)
        if not p: continue
        for k in('name','plain','check','fix','ex_ai'):
            if edit.get(k): p[k]=edit[k]
        if edit.get('cues') is not None: p['cues']=edit['cues']
        p['origin']='lists'
    for pid,edit in later.get('research',{}).items():
        p=byid.get(pid)
        if p:
            if edit.get('check'): p['check']=edit['check']
            if edit.get('fix'): p['fix']=edit['fix']
    kb['patterns']=[p for p in kb['patterns'] if p['id'] not in dropped]
    return dropped

def apply_styled_library_text(kb,rules,gate):
    """Overlay the styled text for the library and the rules, from style/kb1-3.out.json."""
    lines={}
    for j in(1,2,3):
        if exists('style','kb%d.out.json'%j): lines.update(load('style','kb%d.out.json'%j))
        else: gate.append('kb%d: no styled text yet'%j)
    byid={p['id']:p for p in kb['patterns']}
    for path,text in lines.items():
        if path.startswith('pat.'):
            # A pattern id may itself contain dots, so the field is whatever follows the last one.
            pid=path[4:path.rfind('.')];field=path[path.rfind('.')+1:]
            if pid in byid and isinstance(byid[pid].get(field),str): byid[pid][field]=text
        elif path.startswith('rules.'):
            node=rules;parts=path.split('.')[1:]
            try:
                for p in parts[:-1]: node=node[int(p)] if isinstance(node,list) else node[p]
                last=int(parts[-1]) if isinstance(node,list) else parts[-1]
                if isinstance(node[last],str): node[last]=text
            except Exception: gate.append('kb path failed '+path)

def add_conflict_patterns(kb,coi):
    """Add one library pattern for each type of conflict of interest."""
    for t in coi['types']:
        src=t['src'] or {}
        kb['patterns'].append({'id':'coi-'+t['id'],'name':t['name'],'family':'conflict','detect':'structure','origin':'conflict','headings':[],'plain':t['plain'],'cues':[],'fix':t['guard'],'check':t['check'],'ex_other':t['ex'],'src':src.get('l',''),'url':src.get('u',''),'verified':True})

def library(gate):
    """The pattern library, the rules, the writing style guide and the conflict types."""
    kb=load('kb.json');rules=load('rules.json');research=load('research_add.json')
    add_research_patterns(kb,research)
    add_research_sources(rules,research)
    add_standards_and_conflicts(rules,research)
    edits,later=generated_edits()
    dropped=apply_generated_edits(kb,edits,later)
    print('patterns',len(kb['patterns']),'merged',len(dropped),
          'pack',sum(1 for p in kb['patterns'] if p['origin']=='pack-ai'),
          'with check',sum(1 for p in kb['patterns'] if p.get('check')))
    apply_styled_library_text(kb,rules,gate)
    return kb,rules


# ---- 3. the page

def build_data():
    """Return (data, gate): everything the page needs, and every check that failed."""
    gate=[]
    measures={n:measure(n,gate) for n in MEASURES}
    kb,rules=library(gate)
    print('STYLE GATE:','pass' if not gate else gate)
    coi=load('coi.json')
    add_conflict_patterns(kb,coi)
    return {'measures':measures,'kb':kb,'rules':rules,'style':load('style','style.json'),'coi':coi},gate

def page(data):
    """template.html with the data in place of __DATA__."""
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    return open(os.path.join(HERE,'template.html'),encoding='utf-8').read().replace('__DATA__',payload)

HEAD=('<!doctype html><html lang="en"><head><meta charset="utf-8">'
 '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
 '<meta name="description" content="Legislative Red Team: find out whether a bill does what it says.">'
 '<style>:root{color-scheme:light;box-sizing:border-box}body{margin:0;padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif}img{max-width:100%}[hidden]{display:none!important}</style>'
 '</head><body>\n')
"""The document the page is wrapped in, used by this script and by make_site.py, so the two cannot
drift. Without the doctype a browser renders the page in quirks mode. Without the character set it
guesses, and every middle dot and curly quote comes out as mojibake wherever the server does not
send one. Without the viewport a phone lays the page out at 980 pixels and zooms out. The
published site had all three, because make_site.py added them. The standalone page had none of
them, so the file meant to be opened straight from disk was the one that got it worst."""

def main(argv):
    out=os.path.abspath(argv[0]) if argv else None
    data,gate=build_data()
    if gate: print('The style gate failed. Nothing was written.',file=sys.stderr);return 1
    html=page(data)
    page_dir=out or HERE
    js_dir=out or os.path.join(HERE,'..','build')
    os.makedirs(page_dir,exist_ok=True);os.makedirs(js_dir,exist_ok=True)
    open(os.path.join(page_dir,'legislative-red-team.html'),'w',encoding='utf-8').write(HEAD+html+'\n</body></html>\n')
    # The page script on its own, so it can be checked for syntax without the data around it.
    script=re.findall(r'<script>\n(.*?)</script>',html,re.S)[-1]
    open(os.path.join(js_dir,'demo-app.js'),'w',encoding='utf-8').write(script)
    print(len(html),html.count(chr(0x2014)),html.count(chr(0x2013)))
    return 0

if __name__=='__main__': sys.exit(main(sys.argv[1:]))
