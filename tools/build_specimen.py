#!/usr/bin/env python3
"""Write build/design-specimen.html: one page that shows every design token in both themes,
with the measured contrast ratio beside each color. It is how the project lead checks M0,
step 3 without reading code. The file is build output and is not committed.

Usage: python3 tools/build_specimen.py
"""
import html,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import build_tokens as b
def main():
    T=b.load();css=b.css(T);P=[]
    def sw(th,s,k,label,floor):
        t=T['themes'][th];bg=t[s]['bg'];r=b.contrast(t[s][k],bg)
        return '<tr><td><span class="chip" style="background:var(--%s-%s)"></span></td><td style="color:var(--%s-%s);font-weight:600">%s</td><td>%s</td><td>%.1f to 1 (floor %s)</td></tr>'%(s,k,s,k,label,html.escape(t[s][k]),r,floor)
    for th in('dark','light'):
        t=T['themes'][th]
        P.append('<section data-theme="%s" class="ground theme"><p class="eyebrow">%s theme: %s</p><h1>Legislative Red Team</h1><p class="lead">This sentence is body text on the ground. <a href="#">This is a link.</a> <span style="color:var(--support)">Supports.</span> <span style="color:var(--oppose)">Opposes.</span></p><p><button class="pri">Primary action</button> <button class="pill">Secondary</button></p>'%(th,th.capitalize(),html.escape(t['status'])))
        P.append('<table>'+''.join(sw(th,'ground',k,l,f) for k,l,f in(('fg','Text','4.5'),('fg2','Secondary text','4.5'),('link','Link','4.5'),('support','Support','4.5'),('oppose','Oppose','4.5'),('focus','Focus ring','3')))+'</table>')
        P.append('<div class="sheet card"><h2>A finding sits on a sheet</h2><p class="text">The Secretary <mark>may</mark> issue regulations. This paragraph uses the reading typeface at the reading measure, as the bill text does in the tool. <a href="#">A link on a sheet.</a></p><p class="small">Secondary text on a sheet.</p><p>'+''.join('<span class="tag" style="color:var(--status-%s)">%s %.1f</span> '%(k,k,b.contrast(t['status-color'][k],t['status-color']['tag-bg'])) for k in T['contrast']['status-on-sheet'])+'</p><p><button class="pri">Primary action</button></p><table>'+''.join(sw(th,'sheet',k,l,f) for k,l,f in(('fg','Text','4.5'),('fg2','Secondary text','4.5'),('fg3','Marks and borders only','3'),('link','Link','4.5')))+'</table></div></section>')
    P.append('<section class="sheet scale"><h2>Type sizes</h2>'+''.join('<p style="font-size:var(--text-%s);margin:4px 0">%s: The quick brown fox reads the bill.</p>'%(k,k) for k in T['font']['size'] if k!='display')+'<h2 style="margin-top:20px">Spacing</h2>'+''.join('<div style="display:flex;gap:10px;align-items:center;margin:3px 0"><span style="width:28px" class="small">%s</span><span style="display:block;height:10px;width:var(--space-%s);background:var(--primary-bg)"></span></div>'%(k,k) for k in T['space'] if k!='0')+'</section>')
    page='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Design tokens</title><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600;700&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;0,8..60,700;1,8..60,400&display=swap"><style>'+css+'''
body{margin:0;font:var(--weight-regular) var(--text-16)/var(--leading-body) var(--font-body)}
.theme{background:var(--bg);color:var(--fg);padding:var(--space-32) var(--space-24)}
.theme>*,.scale>*{max-width:var(--measure-wide);margin-left:auto;margin-right:auto}
.eyebrow{font-size:var(--text-small);color:var(--fg2);margin:0 auto var(--space-8)}
h1{font:var(--weight-semibold) var(--text-display)/var(--leading-display) var(--font-head);margin:0 auto var(--space-12)}
h2{font:var(--weight-bold) var(--text-heading)/var(--leading-heading) var(--font-ui);margin:0 0 var(--space-8)}
.lead{font-size:var(--text-lead)} .small{font-size:var(--text-small);color:var(--fg2)}
.text{font:var(--weight-regular) var(--text-17)/var(--leading-text) var(--font-text);max-width:var(--measure-text)}
a{color:var(--link)} mark{background:var(--status-tag-bg);color:inherit;box-shadow:0 0 0 1px var(--status-risk);border-radius:var(--radius-2);padding:0 2px}
.card{border-radius:var(--radius-6);box-shadow:var(--shadow-raised);padding:var(--space-20);margin-top:var(--space-24)}
.scale{padding:var(--space-32) var(--space-24)}
button{border:0;border-radius:var(--radius-control);padding:7px 12px 5px;font:var(--weight-medium) var(--text-control)/var(--leading-tight) var(--font-ui);cursor:pointer}
button:focus-visible{outline:2px solid var(--focus);outline-offset:2px}
.pri{background:var(--primary-bg);color:var(--primary-fg)} .pill{background:var(--fill);color:var(--fg)}
.tag{background:var(--status-tag-bg);border-radius:var(--radius-4);padding:2px 8px;font:var(--weight-semibold) var(--text-small)/1.6 var(--font-ui);display:inline-block;margin:2px 0}
table{border-collapse:collapse;font-size:var(--text-small);margin-top:var(--space-12)} td{padding:3px 14px 3px 0;color:var(--fg2);border-top:1px solid var(--rule)}
.chip{display:inline-block;width:18px;height:18px;border-radius:var(--radius-4);box-shadow:0 0 0 1px var(--rule);vertical-align:middle}
</style></head><body>'''+''.join(P)+'</body></html>\n'
    out=os.path.join(b.ROOT,'build');os.makedirs(out,exist_ok=True)
    open(os.path.join(out,'design-specimen.html'),'w',encoding='utf-8').write(page);print('wrote build/design-specimen.html')
if __name__=='__main__': main()
