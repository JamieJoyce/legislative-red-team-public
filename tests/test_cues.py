"""The cue tier: what it holds, and what it must never be able to hold.

A cue says where to look. A finding says what goes wrong. Decision D29 (November 14, 2026) put
that line in working principle 3.17, and the guard it chose is structural: a cue has no field in
which a statement about a measure could be written. A style convention would drift; a missing
field cannot. These tests hold that guard in the three places it has to hold: the proposed cues
themselves, the tagger's output rules, and the page that shows them.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json,os,re,subprocess,sys,unittest

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(ROOT,'knowledge-index','tools'))
import check_tags  # noqa: E402

def load(*parts):
    with open(os.path.join(ROOT,*parts),encoding='utf-8') as h: return json.load(h)

CUES=load('knowledge-index','merge','candidate-cues.json')
PATTERNS={p['id']:p for p in load('knowledge-index','existing_patterns.json')['patterns']}
with open(os.path.join(ROOT,'demo','template.html'),encoding='utf-8') as h: TEMPLATE=h.read()

def records():
    out={}
    with open(os.path.join(ROOT,'knowledge-index','records.jsonl'),encoding='utf-8') as h:
        for line in h:
            r=json.loads(line);out[r['record_id']]=r
    return out
RECORDS=records()


class TheProposedCues(unittest.TestCase):
    def test_there_is_at_least_one(self):
        self.assertTrue(CUES['cues'])

    def test_each_one_has_what_a_cue_needs(self):
        for c in CUES['cues']:
            for k in ('id','record_ids','source_id','locator','quote','question','targets',
                      'not_pattern_evidence_because','surfaces','confirmed'):
                self.assertIn(k,c,c.get('id'))
            self.assertTrue(c['question'].endswith('?'),c['id'])

    def test_no_cue_carries_a_finding_s_fields(self):
        """The guard of decision D29. A cue with a severity is a finding wearing a cue's name."""
        for c in CUES['cues']:
            for k in ('severity','sev','confidence','conf','plain','tech','use','amendments','am','level'):
                self.assertNotIn(k,c,'%s carries %s'%(c['id'],k))

    def test_every_quote_is_in_its_record_word_for_word(self):
        for c in CUES['cues']:
            for rid in c['record_ids']:
                self.assertIn(rid,RECORDS,rid)
                self.assertIn(c['quote'],RECORDS[rid]['source']['quotes'],c['id'])

    def test_every_record_behind_a_cue_states_no_failure_and_gives_no_fix(self):
        """The test the tagger brief states, applied to the records these cues came from."""
        for c in CUES['cues']:
            for rid in c['record_ids']:
                r=RECORDS[rid]
                self.assertEqual(r['source']['failure_mode'],'','%s has a failure mode'%rid)
                self.assertEqual(r['source']['fix'],'','%s gives a fix'%rid)

    def test_every_target_pattern_exists_and_is_given_a_reason(self):
        for c in CUES['cues']:
            self.assertTrue(c['targets'],c['id'])
            for t in c['targets']:
                self.assertIn(t['id'],PATTERNS,t['id'])
                self.assertTrue(t['why'].strip(),c['id'])

    def test_nothing_is_marked_confirmed_before_pass_2_confirms_it(self):
        for c in CUES['cues']:
            self.assertFalse(c['confirmed'],c['id'])

    def test_a_cue_whose_source_predates_the_index_says_so(self):
        """A 1982 risk heuristic has to be readable as a 1982 risk heuristic."""
        for c in CUES['cues']:
            if c.get('asof'): self.assertRegex(c['asof'],r'^\d{4}$')


class WhatTheTagCheckerRefuses(unittest.TestCase):
    """Decision D29's rules are only real if the checker enforces them."""

    BASE={"record_id":"X","roles":["cue"],
          "patterns":[{"id":"tollgate-provision","adds":["cue"],"why":"w"}],
          "level":"","novel_mechanism":"","technique":"","law":None,"state_only":"no",
          "plantable":"no","changed_since_source":"no","cleanup":"","note":""}

    def run_one(self,**kw):
        t=dict(self.BASE);t.update(kw)
        return check_tags.check([{"record_id":"X"}],[json.dumps(t)],set(PATTERNS))

    def test_a_plain_cue_is_accepted(self):
        self.assertEqual(self.run_one(),[])

    def test_a_record_is_never_both_a_cue_and_evidence(self):
        self.assertTrue(any('never both' in e for e in self.run_one(roles=["cue","pattern_evidence"],level="text")))

    def test_a_cue_may_not_claim_a_case_or_a_fix(self):
        for adds in (["case"],["fix"],["cue","case"]):
            out=self.run_one(patterns=[{"id":"tollgate-provision","adds":adds,"why":"w"}])
            self.assertTrue(out,adds)

    def test_a_cue_has_no_mechanism_because_it_describes_none(self):
        self.assertTrue(any('no novel mechanism' in e for e in self.run_one(novel_mechanism="x")))

    def test_the_role_is_known_to_the_schema_as_well_as_the_checker(self):
        schema=load('knowledge-index','agents','tagger','output.schema.json')
        self.assertIn('cue',schema['properties']['roles']['items']['enum'])
        self.assertIn('cue',check_tags.ROLES)


class TheWorkedExamples(unittest.TestCase):
    def test_the_brief_passes_its_own_examples(self):
        here=os.path.join(ROOT,'knowledge-index','agents','tagger','examples')
        r=subprocess.run([sys.executable,os.path.join(ROOT,'knowledge-index','tools','check_tags.py'),
                          os.path.join(here,'input.json'),os.path.join(here,'expected.jsonl')],
                         capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stdout)

    def test_the_three_disputed_records_are_examples_now(self):
        """Pass 1 of the merge plan says a spot-check disagreement becomes a worked example."""
        here=os.path.join(ROOT,'knowledge-index','agents','tagger','examples')
        got={}
        with open(os.path.join(here,'expected.jsonl'),encoding='utf-8') as h:
            for line in h:
                t=json.loads(line);got[t['record_id']]=t
        for rid in ('SEIDASSELMFLp6-052','SEIDASSELMFLp6-054','SEIDASSELMFLp6-055'):
            self.assertIn(rid,got)
            self.assertIn('cue',got[rid]['roles'],rid)
            self.assertNotIn('pattern_evidence',got[rid]['roles'],rid)


class ThePageThatShowsThem(unittest.TestCase):
    def cue_render(self):
        i=TEMPLATE.index('function cuesHTML(m){')
        return TEMPLATE[i:TEMPLATE.index('function paneFindings(m){',i)]

    def test_the_cue_render_never_reaches_for_a_severity_or_a_confidence(self):
        """Read the code, not the prose. The block's own text says the words "no severity", which
        is the opposite of a severity being used, so the string literals come out first."""
        src=re.sub(r'/\*.*?\*/','',self.cue_render(),flags=re.S)
        src=re.sub(r'"[^"\n]*"|\'[^\'\n]*\'','""',src)
        for bad in ('sev','conf','plain','tech','use','chipRow','SEVN'):
            self.assertNotIn(bad,src,bad)

    def test_a_cue_shows_only_the_fields_a_cue_has(self):
        """g is one cue group. Anything it reads has to be one of these six names."""
        read=set(re.findall(r'\bg\.([a-z_]+)',self.cue_render()))
        self.assertEqual(read-{'words','n','pname','check','pid','fam'},set())

    def test_the_marks_in_the_text_are_off_until_a_reader_asks(self):
        self.assertIn('if(S.cues)cueSpans(m)',TEMPLATE)
        self.assertRegex(TEMPLATE,r'S\.cues=false')

    def test_a_cue_under_a_finding_highlight_is_dropped(self):
        self.assertIn('function cueSpans(m){',TEMPLATE)
        self.assertIn('c.s<r.e&&r.s<c.e',TEMPLATE)

    def test_the_tally_counts_findings_and_not_cues(self):
        i=TEMPLATE.index('function paneOverview(m){')
        tally=TEMPLATE[i:i+400]
        self.assertIn('A.findings.forEach',tally)
        self.assertNotIn('cand',tally)

    def test_what_counts_as_a_finding_says_a_cue_is_not_one(self):
        self.assertIn('A cue is not a finding.',TEMPLATE)

    def test_plain_language_does_not_show_the_analyst_s_check_question(self):
        """The library's check questions are written for an analyst and fail rule 7.1."""
        src=self.cue_render()
        plain=src[src.index('if(pl)return'):src.index('return\'<li><span class="cq">\'+esc(g.check)')]
        self.assertNotIn('g.check',plain)


if __name__=='__main__':
    unittest.main()
