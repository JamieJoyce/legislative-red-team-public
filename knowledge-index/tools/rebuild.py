#!/usr/bin/env python3
"""Rebuild the knowledge index from the files in this repository.

  python3 knowledge-index/tools/rebuild.py --check
      Rebuild in a scratch folder and compare the result with the committed index.
      Exit status 0 means the committed index is exactly what the repository's inputs produce.
      This is what continuous integration runs. It changes no committed file.

  python3 knowledge-index/tools/rebuild.py --write
      Rebuild and overwrite knowledge-index/records.jsonl, sources.json, families.json,
      workflow.json, manifest.json and AUDIT-fields.txt. Use after a deliberate change to the
      inputs, then run tools/check.py and commit the result.

Inputs: enrichment/records, enrichment/fixed, enrichment/verify, sources/text and
sources/source-registry.json. The steps are the final cleanup
(knowledge-index/tools/finalize_records.py) and then the build
(knowledge-index/tools/build_index.py).

The index version that every analysis records is the records_sha256 value in
knowledge-index/manifest.json.
"""
import os,sys,json,glob,hashlib,shutil,tempfile,io,contextlib
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0,HERE)
import finalize_records,build_index

COMPARED=['records.jsonl','sources.json','families.json','workflow.json']

def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()

def build(out):
    fixed=os.path.join(ROOT,'enrichment','fixed')
    keys=sorted(os.path.basename(p)[:-len('.records.jsonl')] for p in glob.glob(os.path.join(glob.escape(fixed),'*.records.jsonl')))
    final=os.path.join(out,'_final')
    counts,aud=finalize_records.finalize(keys,os.path.join(ROOT,'enrichment','records'),fixed,os.path.join(ROOT,'sources','text'),final)
    build_index.OUT=out;build_index.FINAL_DIR=final
    with contextlib.redirect_stdout(io.StringIO()): build_index.main()
    with open(os.path.join(out,'AUDIT-fields.txt'),'w',encoding='utf-8') as f:
        f.write(''.join('\t'.join(a)+'\n' for a in aud))
    shutil.rmtree(final)
    return counts

def main():
    mode=sys.argv[1] if len(sys.argv)>1 else ''
    if mode not in('--check','--write'): sys.exit(__doc__)
    IDX=os.path.join(ROOT,'knowledge-index')
    tmp=tempfile.mkdtemp(prefix='lrt-index-')
    try:
        counts=build(tmp)
        man=json.load(open(os.path.join(tmp,'manifest.json')))
        print('rebuilt: %d records from %d sources, %d cleanup flags'%(man['records'],man['sources'],counts['audit_flags']))
        if mode=='--check':
            bad=[f for f in COMPARED if sha(os.path.join(tmp,f))!=sha(os.path.join(IDX,f))]
            old=json.load(open(os.path.join(IDX,'manifest.json')))
            if old.get('records_sha256')!=man['records_sha256']: bad.append('manifest.json (records_sha256)')
            if sorted(open(os.path.join(tmp,'AUDIT-fields.txt'),encoding='utf-8'))!=sorted(open(os.path.join(IDX,'AUDIT-fields.txt'),encoding='utf-8')): bad.append('AUDIT-fields.txt')
            if bad:
                print('MISMATCH: the committed index differs from a fresh build in: '+', '.join(bad));sys.exit(1)
            print('the committed index matches a fresh build. index version: '+man['records_sha256'])
        else:
            for f in COMPARED+['manifest.json','AUDIT-fields.txt']: shutil.copyfile(os.path.join(tmp,f),os.path.join(IDX,f))
            print('wrote knowledge-index/. index version: '+man['records_sha256'])
    finally:
        shutil.rmtree(tmp,ignore_errors=True)
if __name__=='__main__': main()
