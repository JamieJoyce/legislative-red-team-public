#!/usr/bin/env python3
"""Check that the committed demo page and public site are exactly what the demo source produces.

  python3 tools/check_site.py          compare, change nothing (this is what continuous
                                       integration and tools/check.py run)

Two things are committed that nobody should ever edit by hand:

  demo/legislative-red-team.html   written by python3 demo/build.py
  public-site/                     written by python3 demo/make_site.py

Both are built here into a scratch folder and compared with the committed copies. A mismatch
means one of three things, and the message says which files differ:

  1. A source file in demo/ was changed and the page or the site was not rebuilt. Run
     python3 demo/build.py and python3 demo/make_site.py, then commit the result.
  2. The page or a file in public-site/ was edited by hand. Rebuild it from the source instead.
  3. The build stopped at the style gate. In that case the gate's own message is shown.

Exit status 0 means both match. Nothing in the repository is written either way.
"""
import filecmp,os,subprocess,sys,tempfile

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY=sys.executable

def run(script,out):
    r=subprocess.run([PY,os.path.join(ROOT,'demo',script),out],capture_output=True,text=True,cwd=ROOT)
    if r.returncode!=0:
        print('demo/%s failed:'%script)
        for line in (r.stdout+r.stderr).strip().splitlines()[-20:]: print('  '+line)
        return False
    return True

def differences(built,committed):
    """Every path under the two folders that is missing on one side or differs."""
    out=[]
    cmps=[('',filecmp.dircmp(built,committed))]
    while cmps:
        prefix,d=cmps.pop()
        for name in sorted(d.left_only): out.append(os.path.join(prefix,name)+' (built, not committed)')
        for name in sorted(d.right_only): out.append(os.path.join(prefix,name)+' (committed, not built)')
        for name in sorted(d.diff_files): out.append(os.path.join(prefix,name)+' (differs)')
        for name,sub in sorted(d.subdirs.items()): cmps.append((os.path.join(prefix,name),sub))
    return out

def main():
    tmp=tempfile.mkdtemp(prefix='lrt-site-')
    page_dir=os.path.join(tmp,'page');site_dir=os.path.join(tmp,'site')
    bad=[]
    try:
        if not run('build.py',page_dir): return 1
        built=os.path.join(page_dir,'legislative-red-team.html')
        if not filecmp.cmp(built,os.path.join(ROOT,'demo','legislative-red-team.html'),shallow=False):
            bad.append('demo/legislative-red-team.html (differs). Run python3 demo/build.py')
        if not run('make_site.py',site_dir): return 1
        for d in differences(site_dir,os.path.join(ROOT,'public-site')):
            bad.append('public-site/'+d)
        if bad:
            print('the committed page or site differs from a fresh build:')
            for b in bad: print('  '+b)
            print('Run python3 demo/make_site.py (and python3 demo/build.py) and commit the result.')
            return 1
        print('the demo page and public-site/ are exactly what demo/ produces')
        return 0
    finally:
        import shutil;shutil.rmtree(tmp,ignore_errors=True)

if __name__=='__main__': sys.exit(main())
