"""Fast checks on the repository's fixed commitments. Run by tools/check.py."""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import hashlib,json,os,subprocess,unittest
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX=os.path.join(ROOT,'knowledge-index')

class PatternLibrary(unittest.TestCase):
    """No pattern is ever removed (CLAUDE.md, "The project lead decides", item 5). The library began with 331 patterns."""
    def setUp(self):
        self.patterns=json.load(open(os.path.join(IDX,'existing_patterns.json'),encoding='utf-8'))['patterns']
    def test_at_least_331_patterns(self):
        self.assertGreaterEqual(len(self.patterns),331)
    def test_ids_are_unique(self):
        ids=[p['id'] for p in self.patterns];self.assertEqual(len(ids),len(set(ids)))
    def test_every_original_pattern_is_still_present(self):
        original=json.load(open(os.path.join(ROOT,'tests','data','original_pattern_ids.json')))
        missing=sorted(set(original)-{p['id'] for p in self.patterns})
        self.assertEqual(missing,[],'patterns removed from the library: %s'%missing)

class IndexManifest(unittest.TestCase):
    """The manifest describes the records file that is actually committed."""
    def setUp(self):
        self.man=json.load(open(os.path.join(IDX,'manifest.json')))
    def test_hash_matches_records_file(self):
        h=hashlib.sha256(open(os.path.join(IDX,'records.jsonl'),'rb').read()).hexdigest()
        self.assertEqual(h,self.man['records_sha256'])
    def test_record_count_matches(self):
        n=sum(1 for l in open(os.path.join(IDX,'records.jsonl'),'rb') if l.strip())
        self.assertEqual(n,self.man['records'])
    def test_schema_is_valid_json_with_required_fields(self):
        s=json.load(open(os.path.join(IDX,'schema','record.schema.json')))
        self.assertIn('required',s);self.assertIn('type',s['properties'])

class NoSecrets(unittest.TestCase):
    """Keys, tokens and passwords are never committed (CLAUDE.md, repository rule 5)."""
    def test_no_key_or_env_file_is_tracked(self):
        out=subprocess.run(['git','-C',ROOT,'ls-files'],capture_output=True,text=True,check=True).stdout.splitlines()
        bad=[f for f in out if os.path.basename(f) in('.env','.lrt-api-key') or f.endswith(('.pem','.key')) or os.path.basename(f).startswith('.env.') and not f.endswith('.example')]
        self.assertEqual(bad,[])

if __name__=='__main__': unittest.main()


class ThePreCommitHook(unittest.TestCase):
    """Running the checks and then editing a file before committing broke continuous integration
    twice on November 14, 2026. The hook re-runs them, so the gap cannot reopen."""

    def hook(self):
        return os.path.join(ROOT,'tools','hooks','pre-commit')

    def test_the_hook_and_its_installer_exist_and_are_executable(self):
        for p in (self.hook(), os.path.join(ROOT,'tools','install-hooks.sh')):
            self.assertTrue(os.path.exists(p),p)
            self.assertTrue(os.access(p,os.X_OK),'%s is not executable'%p)

    def test_the_hook_runs_the_check(self):
        with open(self.hook(),encoding='utf-8') as f: text=f.read()
        self.assertIn('tools/check.py --fast',text)
        self.assertIn('exit 1',text)

    def test_the_hook_says_how_to_skip_it(self):
        """A check with no deliberate way past it gets worked around instead of used."""
        with open(self.hook(),encoding='utf-8') as f: text=f.read()
        self.assertIn('--no-verify',text)

    def test_claude_md_tells_a_new_clone_to_install_it(self):
        with open(os.path.join(ROOT,'CLAUDE.md'),encoding='utf-8') as f: text=f.read()
        self.assertIn('bash tools/install-hooks.sh',text)


class TheMergedLibrary(unittest.TestCase):
    """The merge's output. The one thing that must never happen here is an original pattern
    changing, because the 331 are the material the project rests on."""

    def lib(self):
        with open(os.path.join(IDX,'pattern-library.json'),encoding='utf-8') as f:
            return json.load(f)

    def originals(self):
        with open(os.path.join(IDX,'existing_patterns.json'),encoding='utf-8') as f:
            return {p['id']:p for p in json.load(f)['patterns']}

    def test_every_original_pattern_is_there(self):
        """Every one of the 331, and the library may now hold more (D64)."""
        ids={p['id'] for p in self.lib()['patterns']}
        self.assertEqual(set(self.originals())-ids,set(),'an original pattern is missing')
        vetted=[p for p in self.lib()['patterns'] if p.get('vetting')=='project_lead_vetted']
        self.assertEqual(len(vetted),331)
        self.assertEqual({p['id'] for p in vetted},set(self.originals()))

    def test_a_proposed_pattern_is_marked_as_one(self):
        """Nothing has to guess which patterns a human vetted."""
        for p in self.lib()['patterns']:
            self.assertIn(p.get('vetting'),('project_lead_vetted','wave1_pass3_proposed'),p['id'])

    def test_not_one_original_field_changed(self):
        O=self.originals()
        for p in self.lib()['patterns']:
            if p['id'] not in O:
                continue        # a proposed pattern has no original to differ from
            for k,v in O[p['id']].items():
                self.assertEqual(p[k],v,'%s.%s changed'%(p['id'],k))

    def test_a_held_field_is_not_offered_as_usable(self):
        """Project lead, November 15, 2026: set aside what is undecided and merge the rest. A
        step reading `usable` must not be able to act on an unsettled answer."""
        for p in self.lib()['patterns']:
            for h in p['held']:
                self.assertNotIn(h['field'],p['usable'],p['id'])

    def test_every_held_mark_says_why_and_until_what(self):
        for p in self.lib()['patterns']:
            for h in p['held']:
                self.assertTrue(h['reason'].strip(),p['id'])
                self.assertTrue(h['until'].strip(),p['id'])

    def test_nothing_is_excluded_for_being_held(self):
        """A pattern the tool cannot yet use is still a pattern whose evidence is kept."""
        held=[p for p in self.lib()['patterns'] if p['held']]
        self.assertTrue(held)
        self.assertTrue(any(p['sources'] for p in held),
                        'a held pattern should still carry its records')

    def test_every_merged_pattern_has_a_level_unless_it_is_held(self):
        for p in self.lib()['patterns']:
            if p['merged'] and not any(h['field']=='level' for h in p['held']):
                self.assertIn('level',p['usable'],p['id'])

    def test_the_held_list_is_the_only_source_of_held_marks(self):
        with open(os.path.join(IDX,'merge','held.json'),encoding='utf-8') as f:
            want={h['pattern_id'] for h in json.load(f)['held']}
        got={p['id'] for p in self.lib()['patterns'] if p['held']}
        self.assertEqual(got,want)
