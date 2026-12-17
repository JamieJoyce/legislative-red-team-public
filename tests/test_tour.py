"""When the guided tour opens itself, and the four cases where it must not.

Decision D87 (project lead, November 17, 2026): the tour keeps opening on its own, but only for a
reader who has never seen it, and only after five seconds, and the first click or key press calls
it off. Claude had recommended removing the automatic start altogether; the project lead decided
otherwise, which is the project lead's call.

These are structural checks on `demo/template.html`, because the behaviour is a timer and two DOM
listeners and `tools/check.py` runs without a browser. The behaviour itself was checked in a real
browser on November 17, 2026, loading the page four ways: left alone it opened at 5.06 seconds;
clicked at 1.2 seconds it never opened; for a reader who had seen it before it never opened; and
for a reader arriving on a shared address such as #saa/analysis/wording it never opened.
"""
import os,re,unittest

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT,'demo','template.html'),encoding='utf-8') as h: TEMPLATE=h.read()

START=re.search(r'if\(!ls\("toured"\).*?addEventListener\("keydown",tourCancel,true\)\}',TEMPLATE,re.S)


class TheTourOpensItself(unittest.TestCase):

    def test_the_block_is_still_there(self):
        self.assertIsNotNone(START,'the automatic start of the tour is gone from demo/template.html')

    def test_it_waits_five_seconds(self):
        self.assertIn('},5000)',START.group(0),
                      'the tour no longer waits five seconds before opening itself')

    def test_a_click_or_a_key_press_calls_it_off(self):
        block=START.group(0)
        self.assertIn('clearTimeout(tourWait)',block)
        for event in ('click','keydown'):
            self.assertIn('document.addEventListener("%s",tourCancel,true)'%event,block,
                          'a %s no longer stops the tour opening on a reader who has started using the page'%event)

    def test_calling_it_off_removes_its_own_listeners(self):
        block=START.group(0)
        for event in ('click','keydown'):
            self.assertIn('document.removeEventListener("%s",tourCancel,true)'%event,block,
                          'the %s listener is never removed, so it outlives the timer it was watching'%event)

    def test_it_is_capturing_so_nothing_can_swallow_the_click_first(self):
        self.assertEqual(START.group(0).count(',true)'),4,
                         'the listeners must be added and removed in the capture phase')


class TheThreeCasesItMustNotOpen(unittest.TestCase):
    """Each guard is a separate promise to the reader, so each is held separately."""

    def test_not_for_a_reader_who_has_seen_it(self):
        self.assertTrue(START.group(0).startswith('if(!ls("toured")'),
                        'the tour would open again for someone who has already been through it')

    def test_not_anywhere_but_the_front_page(self):
        self.assertIn('S.view==="home"',START.group(0))

    def test_not_for_a_reader_who_arrived_on_a_shared_address(self):
        self.assertIn('!ADDR_ARRIVED',START.group(0),
                      'someone following a link to one page would be shown the tour instead')

    def test_it_checks_again_when_the_timer_fires(self):
        """Five seconds is long enough for the reader to have moved somewhere else first."""
        self.assertIn('if(TI<0&&S.view==="home")tourStart()',START.group(0),
                      'the tour would open over whatever page the reader had moved to')


if __name__=='__main__':
    unittest.main()
