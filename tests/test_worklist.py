"""The pass 0 worklist builder and the helper-agent folder builder.

Both exist so that a wave can be rebuilt from the index at any time: the batches a wave's
taggers read, the sample its blind checker reads, and the folder each agent works in. The tests
hold the three properties that a later wave depends on and that nothing else would catch: a
record already tagged is not handed out again, a sample is reproducible from its seed, and the
tagger's own worked examples are never drawn into a sample (both taggers were shown those
answers, so comparing them would measure nothing).
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json,os,shutil,sys,tempfile,unittest
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(ROOT,'knowledge-index','tools'))
import merge_worklist,agent_folder

def views(n,start=0):
    return [{'record_id':'REC-%03d'%i,'source_id':'S','type':'loophole','title':'t','group':'g',
             'statement':'s','failure_mode':'','exceptions':'','source_cues':'','source_fix':'',
             'reader_fix':'','reader_note':'','currency_flag':'','federal_applicability':'direct',
             'source_year':1917} for i in range(start,start+n)]

class ExcludingRecordsAlreadyTagged(unittest.TestCase):
    def test_ids_are_read_from_every_named_tag_file(self):
        with tempfile.TemporaryDirectory() as d:
            a=os.path.join(d,'a.jsonl');b=os.path.join(d,'b.jsonl')
            with open(a,'w',encoding='utf-8') as h: h.write('{"record_id":"X-1"}\n\n{"record_id":"X-2"}\n')
            with open(b,'w',encoding='utf-8') as h: h.write('{"record_id":"X-3"}\n')
            self.assertEqual(merge_worklist.tagged_ids(a+','+b),{'X-1','X-2','X-3'})

    def test_the_pilot_files_cover_the_wave_1_records_the_pilot_tagged(self):
        """The two pilot batches that are wave 1 records: 80 loophole and 46 red_flag.
        The pilot's third batch is drafting_principle, which is wave 2."""
        ids=merge_worklist.tagged_ids(','.join(os.path.join(ROOT,p) for p in (
            'knowledge-index/merge/pilot/round8/pilot-loophole-001.jsonl',
            'knowledge-index/merge/pilot/round4/pilot-redflag-001.jsonl')))
        self.assertEqual(len(ids),126)

class DrawingTheSpotCheckSample(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.mkdtemp();self.batches=os.path.join(self.d,'batches');os.makedirs(self.batches)
        with open(os.path.join(self.batches,'b-001.json'),'w',encoding='utf-8') as h: json.dump(views(40),h)
        with open(os.path.join(self.batches,'b-002.json'),'w',encoding='utf-8') as h: json.dump(views(40,40),h)
    def tearDown(self): shutil.rmtree(self.d)
    def draw(self,n,seed,name):
        out=os.path.join(self.d,name);merge_worklist.draw_sample(self.batches,n,seed,out)
        with open(out,encoding='utf-8') as h: return [r['record_id'] for r in json.load(h)]

    def test_the_same_seed_draws_the_same_records(self):
        self.assertEqual(self.draw(20,'20261116','one.json'),self.draw(20,'20261116','two.json'))

    def test_a_different_seed_draws_different_records(self):
        self.assertNotEqual(self.draw(20,'20261116','one.json'),self.draw(20,'20261117','two.json'))

    def test_the_sample_is_drawn_across_every_batch_in_the_folder(self):
        drawn=self.draw(40,'20261116','one.json')
        self.assertEqual(len(drawn),40)
        self.assertTrue(any(int(i.split('-')[1])>=40 for i in drawn))
        self.assertTrue(any(int(i.split('-')[1])<40 for i in drawn))

    def test_it_refuses_to_draw_more_than_the_pool_holds(self):
        with self.assertRaises(SystemExit): self.draw(200,'20261116','one.json')

    def test_a_worked_example_is_never_drawn(self):
        """The comparison leaves worked examples out, so drawing one wastes a record of the
        sample and measures nothing (pilot round 5, the fourth point its batch tagger raised)."""
        ex=sorted(merge_worklist.example_ids())[:3]
        with open(os.path.join(self.batches,'b-003.json'),'w',encoding='utf-8') as h:
            json.dump([dict(v,record_id=i) for v,i in zip(views(3),ex)],h)
        drawn=self.draw(80,'20261116','all.json')   # 83 records in the folder, 3 of them examples
        self.assertEqual(len(drawn),80)
        self.assertEqual([i for i in drawn if i in ex],[])
        with self.assertRaises(SystemExit): self.draw(81,'20261116','over.json')

class TheAgentFolder(unittest.TestCase):
    def test_it_holds_the_brief_the_schema_the_examples_and_the_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            inp=os.path.join(d,'batch.json')
            with open(inp,'w',encoding='utf-8') as h: json.dump(views(2),h)
            out=os.path.join(d,'agent')
            sys.argv=['agent_folder.py','tagger',out,inp]
            agent_folder.main()
            for f in ('BRIEF.md','output.schema.json','batch.json'): self.assertTrue(os.path.exists(os.path.join(out,f)),f)
            self.assertTrue(os.path.exists(os.path.join(out,'examples','input.json')))

    def test_it_refuses_an_agent_that_does_not_exist(self):
        with tempfile.TemporaryDirectory() as d:
            inp=os.path.join(d,'x.json');open(inp,'w').close()
            sys.argv=['agent_folder.py','no-such-agent',os.path.join(d,'a'),inp]
            with self.assertRaises(SystemExit): agent_folder.main()

    def test_it_refuses_an_input_that_does_not_exist(self):
        with tempfile.TemporaryDirectory() as d:
            sys.argv=['agent_folder.py','tagger',os.path.join(d,'a'),os.path.join(d,'missing.json')]
            with self.assertRaises(SystemExit): agent_folder.main()

class TheWaveModesOfThePassBuilders(unittest.TestCase):
    """Pass 3 and pass 4 could only build the pilot's task. Each now takes its tag and verdict
    files by name, which is what a wave needs. The test holds the two modes to each other: given
    the pilot's own files, the wave mode must produce the pilot's task byte for byte, so the
    generalization cannot quietly change what the pilot built."""
    PILOT_TAGS=('knowledge-index/merge/pilot/round8/pilot-loophole-001.jsonl,'
                'knowledge-index/merge/pilot/round4/pilot-redflag-001.jsonl,'
                'knowledge-index/merge/pilot/round4/pilot-drafting-001.jsonl')
    PILOT_VERDICTS='knowledge-index/merge/pilot/pass2/verdicts.jsonl'

    def test_pass3_named_files_build_the_pilot_pool(self):
        import pass3_task
        with tempfile.TemporaryDirectory() as d:
            a=pass3_task.build(pass3_task.pool(pass3_task.PILOT_TAGS,pass3_task.PILOT_VERDICTS),os.path.join(d,'a'))
            b=pass3_task.build(pass3_task.pool(self.PILOT_TAGS.split(','),self.PILOT_VERDICTS),os.path.join(d,'b'))
            self.assertEqual(a,b)
            self.assertEqual(len(a['records']),63)

    def test_pass4_named_files_build_the_pilot_tasks(self):
        import pass4_tasks
        with tempfile.TemporaryDirectory() as d:
            a=pass4_tasks.build(pass4_tasks.links(pass4_tasks.PILOT_TAGS,pass4_tasks.PILOT_VERDICTS),os.path.join(d,'a'))
            b=pass4_tasks.build(pass4_tasks.links(self.PILOT_TAGS.split(','),self.PILOT_VERDICTS),os.path.join(d,'b'))
            self.assertEqual(a,b)

    def test_pass3_takes_no_verdicts_before_pass_2_has_run(self):
        import pass3_task
        found=pass3_task.pool(self.PILOT_TAGS.split(','),None)
        self.assertTrue(all(src=='pass 1' for v in found.values() for src,_ in v))

class TheDashLintSkipForDrawnSamples(unittest.TestCase):
    """A drawn spot-check sample is a copy of the index's own record views, so it carries the
    sources' em dashes and is skipped. The tag files beside it are the agents' own writing and
    must stay in the lint: the brief forbids a dash and check_tags.py refuses one. This holds the
    skip to that one file ending, because a skip that reached the tag files would silently stop
    enforcing a rule two separate checks exist to enforce."""
    def lint(self):
        sys.path.insert(0,os.path.join(ROOT,'tools'))
        import lint_text
        return lint_text

    def test_a_drawn_sample_is_skipped(self):
        self.assertTrue('knowledge-index/merge/wave1/pass1/check.sample.json'.endswith(self.lint().SKIP_SUFFIX))

    def test_the_tag_files_beside_it_are_not_skipped(self):
        lint=self.lint()
        for f in ('knowledge-index/merge/wave1/pass1/wave1-rest-001.jsonl',
                  'knowledge-index/merge/wave1/pass1/check.jsonl',
                  'knowledge-index/merge/wave1/README.md'):
            self.assertFalse(f.startswith(lint.SKIP),f)
            self.assertFalse(f.endswith(lint.SKIP_SUFFIX),f)

    def test_no_committed_tag_file_carries_a_dash(self):
        """What the skip must not be hiding."""
        import glob as g
        files=g.glob(os.path.join(ROOT,'knowledge-index','merge','wave1','pass1','*.jsonl'))
        self.assertGreaterEqual(len(files),15)
        for f in files:
            with open(f,encoding='utf-8') as h: text=h.read()
            self.assertNotIn(chr(0x2014),text,f)
            self.assertNotIn(chr(0x2013),text,f)

if __name__=='__main__': unittest.main()
