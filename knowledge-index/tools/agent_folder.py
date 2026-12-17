#!/usr/bin/env python3
"""Assemble the folder one helper agent works in.

  python3 knowledge-index/tools/agent_folder.py <agent> <outdir> <input> [<input> ...]

<agent> is a folder name under knowledge-index/agents/ (tagger, resolver, clusterer, merger).
Its brief, schemas and worked examples are copied into <outdir>, and each <input> file is copied
in beside them, keeping its own name.

Why a folder and not a list of repository paths: a helper agent is given its own folder and
nothing else, so that it cannot see the earlier rounds, the plan, the decisions log or another
agent's answers. Its independence comes from its context (docs/m0-merge-plan.md, pass 1, "What
the check measures now", point 2). Anything the agent must know has to be inside the folder,
which is also why a decision of the project lead's that bears on an agent's judgment is carried
into the agent's own input rather than left in a document it cannot read (decision D36).

Some agents' worked examples are generated rather than committed, because a committed copy would
embed the sources' own words and source files are never edited (repository rule 6). GENERATED
below says which, and the folder is not complete until they are built. A resolver agent found
this the hard way on November 16, 2026: its brief told it to read `examples/tasks.json`, the
folder held only the ids that file is generated from, and it judged 40 links with half of its
answer key unreadable. The pilot's pass 2 had run the same way without anyone noticing.

The folder is scratch and belongs under work/ or tmp/, which git ignores. The agent's output is
copied back into knowledge-index/merge/ once it passes its check.
"""
import os,shutil,sys
HERE=os.path.dirname(os.path.abspath(__file__));IDX=os.path.dirname(HERE)
sys.path.insert(0,HERE)

def _resolver_examples(out):
    import pass2_tasks
    pass2_tasks.build_examples(os.path.join(out,'examples'))

def _clusterer_examples(out):
    import pass3_task
    pass3_task.build_examples(os.path.join(out,'examples'))

def _merger_examples(out):
    import pass4_tasks
    pass4_tasks.build_examples(os.path.join(out,'examples'))

# agent name -> the function that builds the worked-example files its brief names. A test reads
# every brief, finds the example files it tells the agent to read, and fails when the assembled
# folder lacks one, so this table cannot fall behind a brief again. That test found the merger's
# missing examples straight after the resolver's, before pass 4 had run even once.
GENERATED={'resolver':_resolver_examples,'clusterer':_clusterer_examples,'merger':_merger_examples}

def main():
    a=sys.argv[1:]
    if len(a)<3: sys.exit(__doc__)
    agent,out,inputs=a[0],a[1],a[2:]
    src=os.path.join(IDX,'agents',agent)
    if not os.path.isdir(src): sys.exit('no such agent folder: %s'%src)
    if os.path.isdir(out): shutil.rmtree(out)
    shutil.copytree(src,out)
    if agent in GENERATED: GENERATED[agent](out)
    for f in inputs:
        if not os.path.isfile(f): sys.exit('no such input file: %s'%f)
        shutil.copy(f,os.path.join(out,os.path.basename(f)))
    print('%s folder: %s (%s)'%(agent,out,', '.join(sorted(os.listdir(out)))))
if __name__=='__main__': main()
