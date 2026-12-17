#!/usr/bin/env python3
"""The demo is finished and frozen: demo/ and public-site/ never change (D113).

Project lead, November 18, 2026: "We are done with the demo. ... Nothing is supposed to
change in the demo. It's supposed to remain the same as it was published." All work goes
into version 1 of the software (api/, app/ and the rest), never into the demo.

This check fails if either folder differs, committed or not, from the state that was
published on November 18, 2026 with S. 5653 (commit 696aed3, live at
legislation.societylibrary.org). The two tree hashes below are that state. They change only
when the project lead asks for a change to the demo, recorded in docs/decisions.md.
"""
import os,subprocess,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# D170, December 11, 2026: at the project lead's request an example opens on its full analysis.
# These are the trees after that change. (Before: D148 added a sixth example.)
# D205, December 13, 2026: at launch the demo moves to demo.legislation.societylibrary.org;
# only CNAME and public-CNAME change. (Before: 565c3c60 and 6efdb378, D170.)
FROZEN={'demo':'6d786b930ee243fb115225af5fd7d28007afceb0',
        'public-site':'b7fb2b37068ce1492cf69875a2fde59dc816319f'}
def git(*args):
    return subprocess.run(['git',*args],cwd=ROOT,capture_output=True,text=True)
def main():
    bad=[]
    for folder,want in FROZEN.items():
        got=git('rev-parse','HEAD:'+folder).stdout.strip()
        if got!=want: bad.append('%s/ is committed in a changed state (tree %s, frozen at %s)'%(folder,got[:12],want[:12]))
        dirty=git('status','--porcelain','--',folder).stdout.strip()
        if dirty: bad.append('%s/ has uncommitted changes:\n    '%folder+dirty.replace('\n','\n    '))
    if bad:
        print('The demo is frozen (D113). Version 1 work belongs in api/ and app/, not here.')
        for b in bad: print('  '+b)
        return 1
    print('demo/ and public-site/ are exactly as published on November 18, 2026')
    return 0
if __name__=='__main__': sys.exit(main())
