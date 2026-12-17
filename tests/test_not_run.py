"""A result the analysis never ran on must not report counts, and must not report absences.

Decision D90 (project lead, November 17, 2026). The published site has no model access, so pressing
"Run the red team" classified the measure, scanned it for the pattern library's cue phrases, and
stopped. It then showed the reader "We found 0 issues: 0 serious, 0 important, 0 minor", "None
found" under what the bill leaves out, and "No findings match these filters". Nowhere did it say
the analysis had not run.

That is not a presentation fault, it is the failure working principle 5 and the absence rule exist
to prevent. A statement that nothing is there is a claim, and a claim of absence is shown only
after a search has been made and recorded. No search was made. The reader was told their bill was
clean, by a tool that had not looked.

These checks hold the three things that fix it: the result is marked, the page says so wherever
the reader is, and every count and every statement of absence is held back behind that mark.

Decision D91 (project lead, November 17, 2026) then removed the reason anyone would see that
result on the published site at all: "Just stop people from uploading altogether and say: this
feature is not live yet, but it will be soon!" The form is only offered where an analysis can
actually run. Everything above is kept as the second line of defence, because the same template
runs inside the Claude artifact, where the form is offered and the analysis service can still be
unavailable or slow to answer.
"""
import os,re,unittest

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT,'demo','template.html'),encoding='utf-8') as h: TEMPLATE=h.read()


class TheResultIsMarked(unittest.TestCase):

    def test_the_offline_branch_marks_it(self):
        self.assertIn('if(!sample){base.notRun=true;',TEMPLATE,
                      'a result produced without the analysis running is no longer marked as one')

    def test_there_is_one_test_for_it(self):
        self.assertIn('function notRun(m){return !!(m&&m.analysis&&m.analysis.notRun)}',TEMPLATE)

    def test_it_stops_claiming_which_checks_were_applied(self):
        """offlineClassify sets "All families run.", which on this path is simply untrue."""
        self.assertIn('base.cls.checks="None were applied. The analysis did not run on this site."',TEMPLATE)


class ThePageSaysSoWhereverTheReaderIs(unittest.TestCase):
    """The warning used to live on the form, which the reader has already left."""

    def test_there_is_a_panel(self):
        self.assertIn('function notRunHTML()',TEMPLATE)

    def test_the_banner_carries_it_so_it_shows_in_every_view(self):
        self.assertIn('+(notRun(m)?notRunHTML():"")}',TEMPLATE,
                      'the panel is no longer attached to the banner, so some views would not carry it')

    def test_it_says_the_reader_should_conclude_nothing(self):
        for phrase in ('did not run','means your bill is fine','evidence that this measure is sound'):
            self.assertIn(phrase,TEMPLATE,'the panel no longer says %r'%phrase)

    def test_it_offers_a_finished_analysis_to_look_at(self):
        """So the reader can tell the difference between not run and nothing found."""
        self.assertIn('data-act="view" data-v="saa" data-md="dash" data-t="overview"',TEMPLATE)


class NoCountAndNoAbsenceGoesUnguarded(unittest.TestCase):
    """Each of these four lines told the reader something about their bill that nobody had checked.

    The check is positional: each phrase must sit inside a conditional on notRun. A fifth such
    line added later would not be caught here, so the list below has to be kept up to date by hand
    whenever the page learns to say something new about what it did or did not find.
    """

    CLAIMS=('We found ','None found.','None recorded.','No findings match these filters.')

    def test_each_claim_appears_once(self):
        for claim in self.CLAIMS:
            self.assertEqual(TEMPLATE.count(claim),1,'%r appears more than once, so this check is blind'%claim)

    def test_each_claim_is_held_back(self):
        for claim in self.CLAIMS:
            before=TEMPLATE[max(0,TEMPLATE.index(claim)-320):TEMPLATE.index(claim)]
            self.assertIn('notRun(m)',before,
                          '%r is shown without checking whether the analysis ran'%claim)

    def test_the_tabs_carry_no_counts(self):
        self.assertIn('var ct=notRun(m)?{}:{findings:nT,missing:nM,draft:nA};',TEMPLATE,
                      'the tab headings would show a count of zero for a measure nobody checked')

    def test_nothing_claims_an_analysis_was_produced(self):
        self.assertIn("(A.live&&!notRun(m)?'<div class=\"warn\">This analysis was produced",TEMPLATE,
                      'the summary still tells the reader an analysis was produced from their text')


class TheFormIsOnlyOfferedWhereItWorks(unittest.TestCase):
    """D91. The published site is static and cannot analyze anything, so it does not ask."""

    def test_the_page_knows_whether_it_can_analyze(self):
        self.assertIn('var CAN_ANALYZE=!!(window.claude&&window.claude.use);',TEMPLATE)

    def test_the_form_is_behind_that_gate(self):
        self.assertIn('function newHTML(){if(!CAN_ANALYZE)return notLiveHTML();',TEMPLATE,
                      'the upload form is offered again where no analysis can run')

    def test_the_gate_is_the_runtime_and_not_the_promise_it_returns(self):
        """sample arrives later, so gating on it would flash the wrong page in the artifact."""
        self.assertNotIn('function newHTML(){if(!sample)',TEMPLATE)

    def test_there_is_a_page_saying_it_is_not_live(self):
        self.assertIn('function notLiveHTML()',TEMPLATE)
        for phrase in ('not live yet','It will be soon'):
            self.assertIn(phrase,TEMPLATE,'the page no longer says %r'%phrase)

    def test_it_sends_the_reader_somewhere_useful(self):
        self.assertIn('<button type="button" class="btn pri" data-act="examples">',TEMPLATE)

    def test_nothing_still_invites_a_paste(self):
        """Three places used to describe the upload as half working."""
        for gone in ('Paste a bill today',
                     'Upload a bill of your own here',
                     'This demonstration site cannot run a full analysis of a new measure'):
            self.assertNotIn(gone,TEMPLATE,'%r still describes the upload as usable'%gone)


class TheWorkedExamplesAreUntouched(unittest.TestCase):
    """The four stored measures were analyzed, so they keep every count they always had."""

    def test_the_guard_is_on_the_result_and_not_on_the_view(self):
        """Guarding on S.view==="live" would also hide the counts of a real live run inside the
        artifact version, where the full pipeline does run and the counts are earned."""
        self.assertNotIn('S.view==="live"?{}',TEMPLATE)
        self.assertIn('m.analysis.notRun',TEMPLATE)


if __name__=='__main__':
    unittest.main()
