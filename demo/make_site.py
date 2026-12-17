#!/usr/bin/env python3
"""Build the clean public site package from the working files in this folder.

Usage, from any folder: python3 demo/make_site.py [output folder]

The output folder defaults to public-site/ at the repository root. It is deleted and
rewritten, so every file in it is written from a source in this folder and nothing in it
should ever be edited by hand:

  template.html      the whole interface, where design work happens
  public-README.md   the public repository's readme
  public-CNAME       the custom domain the published site answers on
  build.py, style/   the data the page reads and the style gate on it

The public repository is JamieJoyce/legislative-red-team-demo, and GitHub Pages serves the
root of its main branch. It holds two of the files written here, index.html and CNAME, which
follows the hosting decision in docs/HANDOFF-DEMO-ROADMAP.md: the HTML site only, no extra
docs. CNAME is the file that holds the custom domain, so a push to that repository that leaves
it out takes https://legislation.societylibrary.org/ off the site. It is written here for that
reason, and anything published to that repository has to carry it. public-CNAME ends without a
newline on purpose, so that it is byte for byte the file already in the public repository.

The data comes from build.py's build_data(), the same function that builds
demo/legislative-red-team.html, so the two can never disagree. A style gate failure stops this
build as well. This script does not write the standalone page: run python3 demo/build.py for
that.

Two files in the package, src/check_style.py and src/build.py, are generated here rather than
copied, so that the public repository has a short readable build of its own. check_style.py is
cut from style/flatten.py and style/lint.py. Every cut and every edit to the cut text is
checked below, so a change to those files either carries over or fails this build. It is never
silently dropped.
"""
import json,re,os,shutil,subprocess,copy,sys
HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE);sys.path.insert(0,HERE)
from build import build_data,HEAD
OUT=os.path.abspath(sys.argv[1]) if len(sys.argv)>1 else os.path.abspath(os.path.join(HERE,'..','public-site'))

def cut(text,start,end,what):
    """The part of text from start up to end. Fails if either marker has moved."""
    for marker in(start,end):
        if text.count(marker)<1: sys.exit('make_site.py cannot find %r in %s. Update make_site.py.'%(marker,what))
    return text[text.index(start):text.index(end)]

def edit_once(text,old,new,what):
    """Replace old with new, which must appear exactly once."""
    if text.count(old)!=1: sys.exit('make_site.py expected to find %s once and found it %d times. It has been changed, so update make_site.py to match.'%(what,text.count(old)))
    return text.replace(old,new)

def fill(name,parts):
    """One of the package's own programs, from its template in public/.

    The two files the public package builds itself with, src/check_style.py and
    src/build.py, used to sit here as string literals: two whole programs inside
    another program's source, quoted a level deep. They are templates in
    demo/public/ instead (D96), and demo/public/README.md says what fills each
    placeholder. Every placeholder must be there, or the package would ship a
    program with a hole in it.
    """
    text=open(os.path.join(HERE,'public',name),encoding='utf8').read()
    for token,value in parts.items():
        if text.count(token)!=1: sys.exit('make_site.py: %s holds %s %d times, wanted once.'%(name,token,text.count(token)))
        text=text.replace(token,value)
    return text

D,gate=build_data()
if gate: sys.exit('The style gate failed, so no site was written. Run python3 demo/build.py to see why.')
shutil.rmtree(OUT,ignore_errors=True);os.makedirs(OUT+'/src/data/measures');os.makedirs(OUT+'/docs')
def dump(o,p): json.dump(o,open(p,'w',encoding='utf8'),ensure_ascii=False,indent=1)
for k,m in D['measures'].items(): dump({'text':m['text'],'professional':m['analysis'],'plain':m['pla']},f'{OUT}/src/data/measures/{k}.json')
dump(D['kb'],OUT+'/src/data/knowledge-base.json');dump(D['rules'],OUT+'/src/data/rules.json');dump(D['coi'],OUT+'/src/data/conflict-types.json');dump(D['style'],OUT+'/src/data/style-guide.json')
shutil.copy('template.html',OUT+'/src/template.html')
# ---- style checker: one self-contained file
fl=cut(open('style/flatten.py').read(),'KEYS=',"if __name__=='__main__':",'style/flatten.py')
body=cut(open('style/lint.py').read(),'VERB=',"if __name__=='__main__':",'style/lint.py')
# In the package there is no flattened original to compare keys against, so the check becomes
# one on lines that have no professional counterpart.
body=edit_once(body,
  "    if set(F)!=set(base): iss.append(f'{level}: keys differ: missing {sorted(set(base)-set(F))[:5]} extra {sorted(set(F)-set(base))[:5]}')",
  "    extra=sorted(set(F)-set(base))\n    if extra: iss.append(f'{level}: lines with no professional counterpart: {extra[:5]}')",
  'the key check in style/lint.py')
chk=fill('check_style.py.in',{'{{FLATTEN}}':fl,'{{CHECKS}}':body})
open(OUT+'/src/check_style.py','w').write(chk)
open(OUT+'/src/build.py','w').write(fill('build.py.in',{'{{HEAD}}':repr(HEAD)}))
# ---- docs
G=D['style'];C=D['coi']
md=["# Writing style guide","","Every line the tool shows is written to this guide and checked against it.","","## The test","",G['test'],"","## Rules for all text",""]+["- "+x for x in G['all']]+["","## Plain language",""]+["- "+x for x in G['plain']]+["","## Professional",""]+["- "+x for x in G['pro']]+["","## Examples",""]
for e in G['examples']: md+=["**Fails the guide:** "+e['bad'],"","Why: "+e['why'],"","Plain language: "+e['plain'],"","Professional: "+e['pro'],""]
open(OUT+'/docs/style-guide.md','w').write("\n".join(md)+"\n")
md=["# Conflict of interest review","",C['intro'],"",C['neutral'],"","## Order of work",""]+["- **"+a+".** "+b for a,b in C['levels']]+["","## Jobs to look for in the text",""]+["- "+x for x in C['jobs']]+["","## Ties to look for",""]+["- "+x for x in C['ties']]+["","## Safeguards to look for",""]+["- "+x for x in C['guards']]+["","## Types of conflict",""]
for x in C['types']:
    md+=["### "+x['name'],"",x['plain'],"","What to check: "+x['check'],"","Safeguards: "+x['guard'],""]
    if x['ex']: md+=["Documented example: "+x['ex']+" ["+x['src']['l']+"]("+x['src']['u']+")"+((" and ["+x['src2']['l']+"]("+x['src2']['u']+")") if x.get('src2') else ""),""]
open(OUT+'/docs/conflict-of-interest-review.md','w').write("\n".join(md)+"\n")
open(OUT+'/.nojekyll','w').write('')
shutil.copy('public-README.md',OUT+'/README.md')
shutil.copy('public-CNAME',OUT+'/CNAME')
r=subprocess.run(['python3',OUT+'/src/build.py'],capture_output=True,text=True);print(r.stdout[-600:],r.stderr[-400:])
