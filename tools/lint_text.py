#!/usr/bin/env python3
"""Fail if a file written for this project contains an em dash or an en dash.

Rule: nothing the tool writes, and nothing written in this repository, uses em dashes
(CLAUDE.md, standing rule 8; docs/working-principles.md, rule 7.8). En dashes are held to the same rule.

Checked: every tracked text file except the folders listed in SKIP and the file endings listed
in SKIP_SUFFIX. Those hold other people's words copied exactly (source texts, extraction
records, drawn samples of them, model outputs kept as evidence) or the retired demo, and they
are never edited to satisfy this check.

Usage: python3 tools/lint_text.py     Exit status 0 means no dash was found.
"""
import os,subprocess,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP=('sources/','enrichment/','demo/','evaluation-set/cases/','evaluation-set/trial-2026-11-12/','evaluation-set/suite-v1/gen/',
      'knowledge-index/records.jsonl','knowledge-index/existing_patterns.json','knowledge-index/sources.json','knowledge-index/families.json',
      'knowledge-index/AUDIT-fields.txt','knowledge-index/feedback/',
      # The merged library and the merge passes' outputs quote the sources word for word,
      # and statutory style uses em dashes freely. A quote is the source's words, not the
      # project's, so it is never altered to satisfy this check (repository rule 6).
      'knowledge-index/pattern-library.json','knowledge-index/techniques.json',
      'knowledge-index/merge/pilot/pass4/')
# A drawn sample is a copy of the index's own record views, kept so that a spot-check can be
# rebuilt and compared later. It is the sources' words, not the project's, so it is never edited
# to satisfy this check. The tag files beside it are the agents' own writing and stay in: the
# tagger brief forbids a dash and knowledge-index/tools/check_tags.py refuses one.
SKIP_SUFFIX=('.sample.json',)
EXT=('.md','.py','.txt','.json','.yml','.yaml','.toml','.html','.css','.js','.ts','.tsx','.sql','.sh','.cfg','.ini')
DASHES=(chr(0x2014),chr(0x2013))
def files():
    out=subprocess.run(['git','-C',ROOT,'ls-files','-z','--cached','--others','--exclude-standard'],capture_output=True,check=True).stdout.decode('utf-8')
    for f in out.split('\0'):
        if f and f.endswith(EXT) and not f.startswith(SKIP) and not f.endswith(SKIP_SUFFIX) and os.path.isfile(os.path.join(ROOT,f)): yield f
def main():
    bad=[];n=0
    for f in files():
        n+=1
        for i,line in enumerate(open(os.path.join(ROOT,f),encoding='utf-8',errors='replace'),1):
            if any(d in line for d in DASHES): bad.append('%s:%d: %s'%(f,i,line.strip()[:100]))
    print('%d files checked for dashes'%n)
    for b in bad: print('  DASH '+b)
    return 1 if bad else 0
if __name__=='__main__': sys.exit(main())
