#!/usr/bin/env python3
"""Run every check a change must pass. Continuous integration runs exactly this.

Usage, from any folder: python3 tools/check.py          all checks (about one minute)
                        python3 tools/check.py --fast   skip the two slow index checks

Checks, in order:
  1. tests       every automated test in tests/
  2. dash lint   no em dash or en dash in project-written files (tools/lint_text.py)
  3. tokens      app/design/tokens.css and tokens.ts match tokens.json (tools/build_tokens.py)
  4. demo site   the committed demo page and public-site/ are exactly what demo/ produces
                 (tools/check_site.py)
  5. index build the committed knowledge index is exactly what the repository's inputs produce
                 (knowledge-index/tools/rebuild.py --check)
  7. library build the committed pattern library is exactly what the originals, the merge and the
                held list produce
  8. routing     the committed routing is exactly what the records and the stage map produce
  9. web api     the API's HTTP routes, including the play-once rule (tests/web_api_check.py)
                 the amendment route (tests/web_amend_check.py) and the hosted server
                 (tests/web_serve_check.py), run with the Python
                 that has api/requirements.txt installed
 10. web app     the web app in app/ type checks, passes its tests and builds (tools/check_app.py)
 11. demo frozen demo/ and public-site/ are exactly as published (tools/check_demo_frozen.py, D113)
 12. methods     no step prompt or method setting changed without the project lead's decision (tools/check_methods.py, D140)
  6. index valid every record has its required fields and every quote, source example and
                 source cue appears word for word in its source text
                 (knowledge-index/tools/validate_index.py)

Each check prints PASS or FAIL. Exit status 0 means every check passed.
"""
import os,subprocess,sys,time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY=sys.executable
# The API's HTTP routes need FastAPI (api/requirements.txt, D104). Locally that is
# var/venv; in continuous integration it is the runner's own Python, which has it
# installed. If neither has it, the check fails and says how to install it. var/ is the
# main checkout's, so a worktree (the Ship button's flow builds in one) finds it too (D123).
sys.path.insert(0,ROOT)
from infra.paths import main_checkout
VENV=os.path.join(main_checkout(),'var','venv','bin','python')
WEBPY=VENV if os.path.exists(VENV) else PY
CHECKS=[('tests',[PY,'-m','unittest','discover','-s','tests','-t','.'],False),
        ('dash lint',[PY,'tools/lint_text.py'],False),
        ('design tokens',[PY,'tools/build_tokens.py','--check'],False),
        ('demo site',[PY,'tools/check_site.py'],False),
        ('index build',[PY,'knowledge-index/tools/rebuild.py','--check'],True),
        ('index valid',[PY,'knowledge-index/tools/validate_index.py'],True),
        ('library build',[PY,'knowledge-index/tools/build_library.py','--check'],False),
        ('routing',[PY,'knowledge-index/tools/route.py','--check'],False),
        ('web api',[WEBPY,'-m','unittest','tests/web_api_check.py','tests/web_amend_check.py','tests/web_serve_check.py','tests/web_checkout_check.py'],False),
        ('web app',[PY,'tools/check_app.py'],False),
        ('demo frozen',[PY,'tools/check_demo_frozen.py'],False),
        ('methods',[PY,'tools/check_methods.py'],False)]
def main():
    fast='--fast' in sys.argv;failed=[]
    for name,cmd,slow in CHECKS:
        if fast and slow: print('SKIP  %s'%name);continue
        t=time.time();r=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True)
        tail=(r.stdout+r.stderr).strip().splitlines()
        print('%s  %s (%.0fs)'%('PASS' if r.returncode==0 else 'FAIL',name,time.time()-t))
        for l in (tail[-3:] if r.returncode==0 else tail[-40:]): print('      '+l)
        if r.returncode: failed.append(name)
    print('\n'+('ALL CHECKS PASSED' if not failed else 'FAILED: '+', '.join(failed)))
    return 1 if failed else 0
if __name__=='__main__': sys.exit(main())
