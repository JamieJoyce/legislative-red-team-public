#!/usr/bin/env python3
"""Check the web app in app/: it type checks, its tests pass and it builds.

Run by tools/check.py. It needs Node and the app's packages installed once with
`npm ci` in app/ (continuous integration does that before the checks). It fails,
saying so, when either is missing, rather than passing without having looked.
"""
import os,shutil,subprocess,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP=os.path.join(ROOT,'app')
def main():
    if not os.path.exists(os.path.join(APP,'package.json')):
        print('app/package.json is missing');return 1
    npm=shutil.which('npm')
    if not npm:
        print('Node is not installed: install Node 20 or later, then run npm ci in app/');return 1
    if not os.path.isdir(os.path.join(APP,'node_modules')):
        print('the app packages are not installed: run npm ci in app/');return 1
    for script in ('typecheck','test','build'):
        r=subprocess.run([npm,'run','--silent',script],cwd=APP,capture_output=True,text=True)
        if r.returncode:
            print((r.stdout+r.stderr).strip()[-3000:]);print('FAILED: npm run %s'%script);return 1
        print('npm run %s: ok'%script)
    return 0
if __name__=='__main__': sys.exit(main())
