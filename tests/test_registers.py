"""One register is written, and the step whose job it is writes it.

Project lead, November 17, 2026: "I think we should definitely stop uh, double
writing, or maybe let's make it an option when people upload a bill or they
provide us with the URL that is the bill to be analyzed, that they select plain
view or professional view."

What was happening was worse than double writing. The finding steps wrote every
finding in both registers; P11, the writing step, rewrote both again; and
nothing read P11's output, so its work was discarded and the finding steps'
prose was shown instead. Three writes, one of them wasted entirely, and the
reader saw the register they had not chosen as well as the one they had (D102).
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import analyse  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402

SECTION = 'The Administrator shall issue guidance within 30 days.'
FINDING = {'title': 'The bill sets no consequence for missing the thirty day deadline',
           'substance': 'The bill gives a deadline and attaches no penalty to missing it.',
           'kind': 'defect', 'severity': 'minor', 'confidence': 'high',
           'level': 'text', 'sentences': [1], 'records': ['r1']}


class Writes(model_mod.Model):
    name = 'writes'

    def __init__(self, written=None, held=None):
        self.written = written if written is not None else [
            {'id': 'P04/sec2/a/1', 'text': 'The text the writing step produced.'}]
        self.held = held or []
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        if request.step == 'P04':
            return json.dumps({'findings': [dict(FINDING)]})
        if request.step == 'P11':
            return json.dumps({'written': self.written, 'held': self.held})
        return json.dumps({'findings': []})

    def spent(self):
        return 0.0


def run_claims(the_model, register='plain'):
    context = {'measure': 'SEC. 2. GUIDANCE.\n(a) ' + SECTION,
               'sections': {'sec2/a': SECTION}, 'register': register}
    report = pipeline.run(context, the_model)
    claims = analyse.claims_from(report)
    return analyse.apply_writing(claims, report, register), report


class NoPromptAsksForBothRegisters(unittest.TestCase):

    def body(self, step):
        with open(os.path.join(ROOT, 'api', 'prompts', step + '.txt'),
                  encoding='utf-8') as handle:
            return handle.read()

    def test_no_finding_step_asks_for_plain_or_professional_prose(self):
        for step in pipeline.FIND_STEPS:
            body = self.body(step)
            self.assertNotIn('"plain"', body, step)
            self.assertNotIn('"professional"', body, step)

    def test_the_finding_steps_that_find_things_ask_for_the_substance_once(self):
        for step in ('P04', 'P06'):
            self.assertIn('"substance"', self.body(step), step)

    def test_the_writing_step_returns_one_text(self):
        body = self.body('P11')
        self.assertIn('"text"', body)
        self.assertNotIn('"plain": the plain language version', body)

    def test_the_writing_step_is_told_which_register(self):
        context = {'measure': 'A bill.', 'sections': {}, 'register': 'professional',
                   'carry': {'written_input': [{'id': 'x', 'title': 'T',
                                                'substance': 'S'}]}}
        prompt = pipeline.prompt_for('P11', context)
        self.assertIn('WRITE IN THIS REGISTER: professional', prompt)
        self.assertIn('drafter or counsel', prompt)

    def test_the_register_named_is_the_register_asked_for(self):
        for register in pipeline.REGISTERS:
            context = {'measure': 'A bill.', 'sections': {}, 'register': register,
                       'carry': {'written_input': [{'id': 'x', 'title': 'T',
                                                    'substance': 'S'}]}}
            prompt = pipeline.prompt_for('P11', context)
            self.assertIn('WRITE IN THIS REGISTER: %s' % register, prompt)
            other = [r for r in pipeline.REGISTERS if r != register][0]
            self.assertNotIn('WRITE IN THIS REGISTER: %s' % other, prompt)


class TheWritingStepsTextIsTheTextThatIsShown(unittest.TestCase):

    def test_the_claim_carries_what_p11_wrote(self):
        claims, _ = run_claims(Writes())
        self.assertEqual(claims[0]['text'], 'The text the writing step produced.')

    def test_the_claim_records_which_register_it_is_in(self):
        claims, _ = run_claims(Writes(), register='professional')
        self.assertEqual(claims[0]['register'], 'professional')

    def test_the_style_check_sees_the_written_text(self):
        claims, _ = run_claims(Writes())
        names = [s[0] for s in claims[0]['strings']]
        self.assertEqual(names, ['title', 'text'])
        self.assertEqual(claims[0]['strings'][1][1],
                         'The text the writing step produced.')

    def test_a_finding_the_writing_step_held_is_marked(self):
        the_model = Writes(written=[], held=[{'id': 'P04/sec2/a/1',
                                              'why': 'It cannot be said plainly.'}])
        claims, _ = run_claims(the_model)
        self.assertEqual(claims[0]['held_by_writing'], 'It cannot be said plainly.')
        # Shown in the analyst's words since D137, marked as such.
        self.assertEqual(claims[0]['text'], claims[0]['substance'])
        self.assertTrue(claims[0]['written_from_substance'])

    def test_a_finding_the_writing_step_held_is_shown_in_the_analysts_words(self):
        """D137 reverses D105's handling: a held finding was taken out, which broke the
        rule that nothing is withheld for how it reads (D84). It is shown with the
        finding step's own substance as its text, and the reason is kept."""
        the_model = Writes(written=[], held=[{'id': 'P04/sec2/a/1',
                                              'why': 'It cannot be said plainly.'}])
        got = analyse.analyse('SEC. 2. GUIDANCE.\n(a) ' + SECTION, the_model,
                              index_version='idx-test')
        self.assertEqual([f['claim_id'] for f in got['findings']], ['P04/sec2/a/1'])
        self.assertTrue(got['findings'][0]['written_from_substance'])
        self.assertEqual(got['held_by_writing'],
                         {'P04/sec2/a/1': 'It cannot be said plainly.'})
        outcomes = [e['outcome'] for e in got['by_source']['pipeline']]
        self.assertEqual(outcomes, ['shown_in_analysts_words'])

    def test_a_finding_the_writing_step_wrote_is_shown(self):
        got = analyse.analyse('SEC. 2. GUIDANCE.\n(a) ' + SECTION, Writes(),
                              index_version='idx-test')
        self.assertEqual([f['claim_id'] for f in got['findings']], ['P04/sec2/a/1'])
        self.assertEqual(got['held_by_writing'], {})

    def test_a_finding_the_writing_step_skipped_keeps_its_title_and_no_prose(self):
        claims, _ = run_claims(Writes(written=[]))
        self.assertEqual(claims[0]['text'], '')
        self.assertEqual([s[0] for s in claims[0]['strings']], ['title'])
        self.assertTrue(claims[0]['title'])

    def test_the_substance_survives_for_the_second_register_later(self):
        """The public library lets a reader toggle, so the material must stay."""
        claims, _ = run_claims(Writes())
        self.assertEqual(claims[0]['substance'], FINDING['substance'])


class TheSkepticSeesTheFindingAndNotProse(unittest.TestCase):

    def test_the_skeptic_is_sent_the_substance_not_a_register(self):
        self.assertIn('substance', pipeline.FOR_THE_SKEPTIC)
        self.assertNotIn('professional', pipeline.FOR_THE_SKEPTIC)
        self.assertNotIn('plain', pipeline.FOR_THE_SKEPTIC)

    def test_what_the_skeptic_actually_receives(self):
        the_model = Writes()
        run_claims(the_model)
        sent = next(r for r in the_model.requests if r.step == 'P07')
        carried = sent.prompt.split('FINDINGS:\n')[1].split('\n\nMEASURE')[0]
        self.assertIn('substance', carried)
        self.assertNotIn('professional', carried)


class AReaderChoosesOneRegister(unittest.TestCase):

    def test_both_registers_are_named_and_one_is_the_default(self):
        self.assertEqual(sorted(pipeline.REGISTERS), ['plain', 'professional'])
        self.assertIn(pipeline.DEFAULT_REGISTER, pipeline.REGISTERS)

    def test_every_register_has_a_description_for_the_writing_step(self):
        for register in pipeline.REGISTERS:
            self.assertTrue(pipeline.REGISTER_MEANS.get(register), register)

    def test_an_unknown_register_is_refused_rather_than_guessed(self):
        self.assertRaises(ValueError, analyse.analyse, 'SEC. 1. A.\nText.',
                          Writes(), register='breezy')

    def test_the_result_says_which_register_it_is_in(self):
        import credits

        class Priced(Writes):
            def spent(self):
                return 0.0

        got = analyse.analyse('SEC. 2. GUIDANCE.\n(a) ' + SECTION, Priced(),
                              register='professional')
        self.assertEqual(got['register'], 'professional')
        del credits


if __name__ == '__main__':
    unittest.main()
