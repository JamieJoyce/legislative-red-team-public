"""The project's own documents name real, committed files.

Nobody reviews this repository's code, so the documents carry the quality load (CLAUDE.md,
"Who decides"). Their commonest way to go wrong is quietly: a file moves or is renamed, and
every document that names it keeps pointing at nothing.

This checks every path the documents give in full, meaning a backquoted path whose first part is
a folder at the top of this repository, such as `demo/build.py` or `knowledge-index/tools/`.
A relative name such as `build.py`, read in the context of a paragraph about `demo/`, is not
checked: it cannot be resolved without reading the prose.

A path counts as real only if git tracks it, not merely if it is on this machine, so that this
test gives the same answer here and on a clean checkout in continuous integration.

NOT_COMMITTED below lists the full paths that are named on purpose and are not tracked. Each one
says why. A file named in a plan goes here until it is built, and then it comes out.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import os,re,subprocess,unittest

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS=['README.md','CLAUDE.md']+[os.path.join('docs',f) for f in sorted(os.listdir(os.path.join(ROOT,'docs'))) if f.endswith('.md')]
BACKQUOTED=re.compile(r'`([^`\n]+)`')

# Full paths the documents name although git does not track them. Each line says why.
NOT_COMMITTED={
  # Outputs of the pattern merge, specified in docs/m0-merge-plan.md before being built.
  'knowledge-index/merge/tags.jsonl':'written by the merge, M0 steps 5 to 9',
  'knowledge-index/merge/links.jsonl':'written by the merge, M0 steps 5 to 9',
  'knowledge-index/merge/standard-links.jsonl':'written by the merge, M0 steps 5 to 9 (decision D15)',
  'knowledge-index/techniques.json':'written by the merge, M0 steps 5 to 9 (decision D9)',
  'evaluation-set/candidates/':'written alongside the merge, M0 step 12 (decision D10)',
  'build/merge/':'every merge pass writes its task files here, rebuilt from the index at any time; they embed the sources own words, which are never edited',
  'build/merge/pass4/':'the pass 4 merge tasks, rebuilt from the index and the pass 2 verdicts at any time by knowledge-index/tools/pass4_tasks.py; they embed the sources own words, which are never edited',
  'build/merge/novel-rate/':'the novel-rate measurement batch, redrawn at any time by knowledge-index/tools/novel_rate_sample.py; it embeds the sources own words, which are never edited',
  'build/merge/pass3/':'the pass 3 novel pool, rebuilt from the tags and verdicts at any time by knowledge-index/tools/pass3_task.py; it embeds the sources own words, which are never edited',
  'build/merge/pass2/':'pass 2 task files, rebuilt from the tags at any time by knowledge-index/tools/pass2_tasks.py; they embed the sources own words, which are never edited',
  # Local files git ignores on purpose, listed in docs/where-things-are.md section 5.
  'infra/.env':'the local database settings, never committed',
  'var/backups/lrt-db-2026-11-13_192511.sql.gz':'the local database backup, never committed',
  'build/':'build output, rebuilt by the scripts and never committed',
  'var/':'local file storage and database backups on the project lead\'s Mac, never committed',
  # D123: git-ignored data in the main checkout's var/, shared by every worktree.
  'var/corpus/current-law.sqlite':'the current-law corpus, rebuilt by tools/build_corpus.py, never committed (D116, D123)',
  'var/corpus/downloads/':'the corpus build\'s saved downloads, never committed (D123)',
  'var/corpus/current-law.sqlite.building':'the corpus while it is being built, never committed (D123)',
  'var/objects':'the content-addressed object store, never committed (D4, D123)',
  'var/sources':'retrieval records of fetched official texts, never committed (D115, D123)',
  # Files that were deliberately removed, and are named in the past tense where they are named.
  'demo/public-site/':'the duplicate site package, deleted November 13, 2026',
  'public-site/HANDOFF-FOR-DESIGN-CHAT.md':'moved to docs/handoff-site-design.md, November 13, 2026',
  'app/src/front/tourCopy.ts':'the demo-page copy of the tour (D184), removed December 12, 2026 when the tour was built in the tool (D188)',
}

def tracked():
    out=subprocess.run(['git','-C',ROOT,'ls-files','-z'],capture_output=True,check=True).stdout.decode('utf-8')
    return {f for f in out.split('\0') if f}

# A file this repository has renamed. The entries in docs/decisions.md name the
# path that existed on the day they were written, and the record of how the
# project got here is not rewritten (CLAUDE.md, "The project lead decides", item 6).
# So a historical path resolves through this map instead. It is not an excuse for
# a path that was never real: both tests below hold every entry to being a true
# rename, old name gone and new name tracked.
RENAMED={
  'api/analysis.py':'api/analysis_schema.py',   # D96, renamed away from api/analyse.py
  # D96 renamed the pipeline's steps from S01..S11 to P01..P11, so that they can
  # no longer be confused with the knowledge index's stages, which are also
  # numbered S01 to S11 and do not correspond. The prompt files follow the step.
  'api/prompts/S01.txt':'api/prompts/P01.txt',
  'api/prompts/S04.txt':'api/prompts/P04.txt',
  'api/prompts/S07.txt':'api/prompts/P07.txt',
  # D96: a second module named pipeline, beside api/pipeline.py.
  'evaluation-set/runner/pipeline.py':'evaluation-set/runner/demo_prompts.py',
  # D113: the standard-library server that called itself the demo server, though it
  # was version 1 code, is retired; api/web.py replaced it (D104).
  'api/server.py':'api/web.py',
}

def is_real(path,files):
    """True if git tracks this file, or tracks anything inside it when it names a folder."""
    p=path.rstrip('/')
    return p in files or any(f.startswith(p+'/') for f in files)

def top_level_names(files):
    """The top-level names a document can be naming a path in.

    Taken from what git tracks, plus the first part of every allow-list entry, and never from
    this machine's filesystem: `build/` and `var/` are ignored by git, so they exist here and
    not on a clean checkout, and reading the filesystem made this test's answer depend on which
    one it ran on.
    """
    out={f.split('/')[0] for f in files if '/' in f}
    return out|{p.split('/')[0] for p in NOT_COMMITTED if '/' in p}


def full_paths(files):
    """Every backquoted full repository path in the documents, as {path: [documents]}."""
    tops=top_level_names(files)
    out={}
    for doc in DOCS:
        with open(os.path.join(ROOT,doc),encoding='utf-8') as f: text=f.read()
        for m in BACKQUOTED.finditer(text):
            t=m.group(1).strip()
            if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_./-]*',t) or '/' not in t: continue
            if t.split('/')[0] not in tops: continue
            if doc not in out.setdefault(t,[]): out[t].append(doc)
    return out

class EverythingBuiltIsNamedSomewhere(unittest.TestCase):
    """The reverse of test_every_full_path_is_committed, which only catches a document naming a
    file that is gone. This catches a file that exists and no document mentions, which is how
    docs/where-things-are.md came to know nothing about three agent folders and six tools built
    on November 14, 2026."""

    WHERE=['README.md','CLAUDE.md']+[os.path.join('docs',f) for f in sorted(os.listdir(os.path.join(ROOT,'docs'))) if f.endswith('.md')]+[
           os.path.join('knowledge-index','merge','pilot','README.md'),
           os.path.join('knowledge-index','README.md')]

    def prose(self):
        out=[]
        for rel in self.WHERE:
            full=os.path.join(ROOT,rel)
            if os.path.exists(full):
                with open(full,encoding='utf-8') as f: out.append(f.read())
        return '\n'.join(out)

    def test_every_merge_tool_is_named_in_a_document(self):
        text=self.prose()
        missing=[f for f in tracked() if f.startswith(('tools/','knowledge-index/tools/'))
                 and f.endswith('.py') and os.path.basename(f) not in text]
        self.assertEqual(missing,[],'built and named in no document: %s'%missing)

    def test_every_agent_folder_is_named_in_a_document(self):
        text=self.prose()
        base=os.path.join(ROOT,'knowledge-index','agents')
        agents=sorted(d for d in os.listdir(base) if os.path.isdir(os.path.join(base,d))) if os.path.isdir(base) else []
        self.assertTrue(agents,'no agent folders found')
        self.assertEqual([a for a in agents if a not in text],[],
                         'an agent folder no document mentions: %s'%[a for a in agents if a not in text])

    def test_the_hook_is_named_in_a_document(self):
        self.assertIn('install-hooks.sh',self.prose())

class NoTestReadsAnIgnoredFolder(unittest.TestCase):
    """A test that reads build/ or var/ passes where someone has run the tool and fails on a
    clean checkout. tests/test_resolver.py did exactly that and broke continuous integration on
    November 14, 2026, having passed locally. A test that needs a built file builds it into a
    temporary folder."""

    IGNORED=('build', 'var')

    def test_no_test_file_opens_a_path_under_an_ignored_folder(self):
        here=os.path.dirname(os.path.abspath(__file__))
        bad=[]
        for name in sorted(os.listdir(here)):
            if not name.startswith('test_') or not name.endswith('.py'): continue
            with open(os.path.join(here,name),encoding='utf-8') as f: text=f.read()
            for folder in self.IGNORED:
                for m in re.finditer(r"ROOT\s*,\s*'%s'"%folder, text):
                    line=text[:m.start()].count('\n')+1
                    bad.append('%s:%d builds a path under %s/'%(name,line,folder))
        self.assertEqual(bad,[],'tests must not read git-ignored folders:\n  '+'\n  '.join(bad))

class DocumentedPaths(unittest.TestCase):
    def setUp(self):
        self.files=tracked();self.paths=full_paths(self.files)

    def test_every_full_path_is_committed(self):
        missing=['%s, named in %s'%(p,' and '.join(d)) for p,d in sorted(self.paths.items())
                 if p not in NOT_COMMITTED and not is_real(p,self.files)
                 and not is_real(RENAMED.get(p,''),self.files)]
        self.assertEqual(missing,[],'paths named in the documents that git does not track:\n  '+'\n  '.join(missing))

    def test_every_rename_is_a_real_rename(self):
        """The new name is tracked and the old name is gone. Otherwise it is not a
        rename, it is a path that stopped being checked."""
        for was,now in sorted(RENAMED.items()):
            self.assertTrue(is_real(now,self.files),'%s is not tracked'%now)
            self.assertFalse(is_real(was,self.files),
                             '%s still exists, so it was not renamed'%was)

    def test_every_rename_is_still_named_in_a_document(self):
        """When nothing names the old path any more, the entry comes out."""
        for was in sorted(RENAMED):
            self.assertIn(was,self.paths,
                          'no document names %s, so remove it from RENAMED'%was)

    def test_the_allow_list_has_no_built_entries(self):
        """A planned file that now exists comes out of NOT_COMMITTED."""
        built=sorted(p for p in NOT_COMMITTED if is_real(p,self.files))
        self.assertEqual(built,[],'these are committed now, so remove them from NOT_COMMITTED in this file: %s'%built)

    def test_the_allow_list_is_still_needed(self):
        """An entry nothing names any more comes out too, so the list cannot grow stale."""
        unused=sorted(p for p in NOT_COMMITTED if p not in self.paths)
        self.assertEqual(unused,[],'no document names these any more, so remove them from NOT_COMMITTED: %s'%unused)

    def test_it_is_actually_reading_the_documents(self):
        self.assertGreater(len(self.paths),40)
        for p in('demo/template.html','tools/check.py','knowledge-index/records.jsonl'): self.assertIn(p,self.paths)

if __name__=='__main__': unittest.main()


class TheReadingAuditSurvives(unittest.TestCase):
    """docs/reading-audit.md is a bookmark the project lead asked for (D63).

    It is the kind of document that gets quietly dropped: it blocks nothing, it
    makes no check fail, and it is a list of Claude's own possible mistakes.
    These tests keep it present and keep it honest about being unreviewed.
    """

    def audit(self):
        with open(os.path.join(ROOT, 'docs', 'reading-audit.md'), encoding='utf-8') as handle:
            return handle.read()

    def prose(self):
        """Whitespace collapsed, because a sentence in a markdown file is line wrapped.

        Searching the raw text for a phrase fails whenever the wrap lands inside
        it, which is the same literal-comparison trap as the kerning in an
        extracted PDF.
        """
        import re
        return re.sub(r'\s+', ' ', self.audit())

    def test_it_exists_and_has_a_worklist(self):
        self.assertGreater(len(self.worklist_rows()), 10, 'the worklist has lost its items')

    def test_it_records_that_no_check_caught_any_of_these(self):
        """Five for five on 17 November. The method depends on knowing that."""
        self.assertIn('Not one was caught by the check that was supposed to cover it',
                      self.prose())

    def worklist_rows(self):
        """Rows of the worklist table only.

        The file holds more than one table, so matching every line that starts
        with a pipe swept in another table's header. Scoped to the section.
        """
        text = self.audit()
        start = text.index('## The worklist')
        end = text.index('##', start + 3)
        rows = []
        for line in text[start:end].splitlines():
            if line.startswith('| ') and not line.startswith('| ---') \
                    and not line.startswith('| # '):
                rows.append(line)
        return rows

    def test_every_worklist_row_names_where_the_thing_lives(self):
        for line in self.worklist_rows():
            self.assertTrue('`' in line or 'D1' in line or 'D3' in line or 'D4' in line
                            or 'D5' in line or 'D6' in line,
                            'a row names no file and no decision: %s' % line[:80])

    def test_it_records_both_confirmed_instances(self):
        text = self.prose()
        self.assertIn('Kingdomware', text)
        self.assertIn('no-protection-from-later-implied-override', text)

    def test_it_says_which_way_the_errors_point(self):
        """The direction is what makes the audit tractable, so it must not be lost."""
        self.assertIn('more restrictive than the material warrants', self.prose())

    def test_it_still_says_nothing_has_been_reviewed(self):
        """When this fails, someone has started the audit, and should say so here."""
        self.assertIn('Nothing in this file is reviewed', self.prose())

    def test_the_decision_that_opened_it_is_in_the_log(self):
        with open(os.path.join(ROOT, 'docs', 'decisions.md'), encoding='utf-8') as handle:
            self.assertIn('### D63.', handle.read())
