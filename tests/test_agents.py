"""Agent briefs: each agent folder's worked examples are valid against the agent's own checker."""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json,os,re,shutil,sys,tempfile,unittest
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(ROOT,'knowledge-index','tools'))
import check_tags

class TaggerExamples(unittest.TestCase):
    D=os.path.join(ROOT,'knowledge-index','agents','tagger')
    def test_expected_answers_are_valid(self):
        with open(os.path.join(self.D,'examples','input.json'),encoding='utf-8') as h: batch=json.load(h)
        with open(os.path.join(self.D,'examples','expected.jsonl'),encoding='utf-8') as h:
            lines=[l for l in h.read().split('\n') if l.strip()]
        self.assertGreaterEqual(len(batch),10)
        self.assertEqual(check_tags.check(batch,lines,check_tags.pattern_ids()),[])
    def test_checker_catches_a_bad_line(self):
        with open(os.path.join(self.D,'examples','input.json'),encoding='utf-8') as h: batch=json.load(h)[:1]
        bad=json.dumps({"record_id":batch[0]['record_id'],"roles":["pattern_evidence"],"patterns":[{"id":"no-such-pattern","adds":["cue"],"why":"x"}],"level":"text","novel_mechanism":"","technique":"","law":None,"state_only":"no","plantable":"no","changed_since_source":"no","cleanup":"","note":""})
        self.assertTrue(any('unknown pattern id' in e for e in check_tags.check(batch,[bad],check_tags.pattern_ids())))
    def test_brief_and_schema_exist(self):
        for f in('BRIEF.md','output.schema.json'): self.assertTrue(os.path.exists(os.path.join(self.D,f)),f)

class TwoGapsTheRound5CheckerFound(unittest.TestCase):
    """A blind tagger reported two instructions in the brief that could not both be followed.
    Both are resolved; these hold the resolutions."""
    D=os.path.join(ROOT,'knowledge-index','agents','tagger')
    def brief(self):
        with open(os.path.join(self.D,'BRIEF.md'),encoding='utf-8') as h: return h.read()

    def test_the_brief_says_which_plantable_rule_wins(self):
        b=self.brief()
        self.assertIn('`kept` is only for a record that has the role',b)

    def test_a_record_that_is_not_evidence_is_not_plantable(self):
        with open(os.path.join(self.D,'examples','input.json'),encoding='utf-8') as h:
            rec=json.load(h)[0]
        tag={"record_id":rec['record_id'],"roles":["technique"],"patterns":[],"level":"",
             "novel_mechanism":"","technique":"a technique","law":None,"state_only":"no",
             "plantable":"kept","changed_since_source":"no","cleanup":"","note":""}
        out=check_tags.check([rec],[json.dumps(tag)],check_tags.pattern_ids())
        self.assertTrue(any('not plantable' in e for e in out),out)
        tag['plantable']='no'
        self.assertEqual(check_tags.check([rec],[json.dumps(tag)],check_tags.pattern_ids()),[])

    def test_the_brief_says_where_a_second_mechanism_goes(self):
        b=self.brief()
        i=b.index('- `novel_mechanism`:')
        field=b[i:b.index('\n- `technique`:',i)]
        self.assertIn('more than one novel mechanism',field)
        self.assertIn('note',field)

if __name__=='__main__': unittest.main()


class AGeneratedWorkedExampleIsActuallyInTheFolder(unittest.TestCase):
    """A helper agent's folder is all it gets, so a brief that names a file the folder lacks is
    an instruction that cannot be followed.

    Nine pass 2 agents found this by reading, and no check did. The resolver's worked examples are
    generated rather than committed, because a committed copy would embed the sources' own words
    and source files are never edited (repository rule 6). Nothing in the folder assembly
    generated them, so every resolver agent in the pilot and in wave 1 judged its links with the
    examples' records and pattern entries missing, while its brief told it those examples carried
    more weight than any general sentence in it.

    A controlled comparison measured the cost at one verdict in 49, on a cue link. These tests
    hold the fix, and hold it generally rather than for the one agent that was caught.
    """

    def folder(self, agent):
        """Assemble the folder exactly as a run does, with a stand-in task file."""
        out = os.path.join(self.tmp, agent)
        task = os.path.join(self.tmp, '%s-input.json' % agent)
        with open(task, 'w', encoding='utf-8') as handle:
            handle.write('{}')
        sys.argv = ['agent_folder.py', agent, out, task]
        import agent_folder
        agent_folder.main()
        return out

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        sys.path.insert(0, os.path.join(ROOT, 'knowledge-index', 'tools'))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_every_example_file_a_brief_names_is_in_the_assembled_folder(self):
        """The general form of the defect: read each brief, find the paths it tells the agent to
        read, and require the assembled folder to hold them."""
        import agent_folder
        for agent in sorted(os.listdir(os.path.join(ROOT, 'knowledge-index', 'agents'))):
            brief_path = os.path.join(ROOT, 'knowledge-index', 'agents', agent, 'BRIEF.md')
            if not os.path.exists(brief_path):
                continue
            with open(brief_path, encoding='utf-8') as handle:
                brief = handle.read()
            named = set(re.findall(r'`(examples/[A-Za-z0-9_.-]+)`', brief))
            if not named:
                continue
            out = self.folder(agent)
            for rel in sorted(named):
                self.assertTrue(os.path.exists(os.path.join(out, rel)),
                                '%s names %s and the assembled folder has no such file'
                                % (agent, rel))

    def test_the_resolvers_examples_carry_their_records_and_patterns(self):
        """Not merely that the file exists: that it holds the two things the agents could not
        see, the full record behind each link and the pattern entry it was judged against."""
        out = self.folder('resolver')
        with open(os.path.join(out, 'examples', 'tasks.json'), encoding='utf-8') as handle:
            task = json.load(handle)
        links = [l for t in task['tasks'] for p in t['patterns'] for l in p['links']]
        self.assertEqual(len(links), 13)
        for t in task['tasks']:
            for p in t['patterns']:
                for key in ('id', 'plain', 'check'):
                    self.assertIn(key, p['pattern'], p['pattern'].get('id'))
                for link in p['links']:
                    self.assertIn('record', link, link['record_id'])
                    self.assertTrue(link['record'].get('source'), link['record_id'])

    def test_every_worked_verdict_has_its_link_in_the_generated_examples(self):
        """An expected verdict whose link is missing teaches nothing and cannot be checked."""
        out = self.folder('resolver')
        with open(os.path.join(out, 'examples', 'tasks.json'), encoding='utf-8') as handle:
            task = json.load(handle)
        have = {(l['record_id'], p['pattern']['id'])
                for t in task['tasks'] for p in t['patterns'] for l in p['links']}
        with open(os.path.join(out, 'examples', 'expected.jsonl'), encoding='utf-8') as handle:
            for line in handle:
                if line.strip():
                    v = json.loads(line)
                    self.assertIn((v['record_id'], v['pattern_id']), have,
                                  '%s / %s' % (v['record_id'], v['pattern_id']))

    def test_the_clusterers_examples_are_generated_too(self):
        out = self.folder('clusterer')
        self.assertTrue(os.path.exists(os.path.join(out, 'examples', 'task.json')))
