"""The front page, and the document both builds are wrapped in.

Decision D87 (project lead, November 17, 2026) replaced the front page: the "What you get" tiles
go, the four worked examples move directly under the hero carrying their counts and a link to each
of their views, what replaces the tiles states what the tool checks against, and the upload feature
is marked as not working yet.

The document checks are here because fixing the page turned one up. The published site had a
doctype, a character set and a viewport because `demo/make_site.py` wrapped it in them. The
standalone `demo/legislative-red-team.html`, which is the file meant to be opened straight from
disk, had none of the three: it rendered in quirks mode, guessed its character set, and laid itself
out at 980 pixels on a phone. Both now come from one constant in `demo/build.py`.
"""
import json,os,re,unittest

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def read(*parts):
    with open(os.path.join(ROOT,*parts),encoding='utf-8') as h: return h.read()

TEMPLATE=read('demo','template.html')
HOME=TEMPLATE[TEMPLATE.index('function homeHTML()'):TEMPLATE.index('var TOUR=[')]
MEASURES=sorted(n[:-5] for n in os.listdir(os.path.join(ROOT,'demo','analysis')) if n.endswith('.json'))


class WhatTheFrontPageShows(unittest.TestCase):

    def test_the_navigation_list_of_views_is_gone(self):
        self.assertNotIn('What you get',TEMPLATE,
                         'the front page is listing our own navigation again')

    def test_the_examples_come_before_anything_else(self):
        self.assertLess(HOME.index('id="examples"'),HOME.index('What it looks for'),
                        'the examples must sit directly under the hero')

    def test_each_card_offers_all_three_views(self):
        for mode in ('brief','dash','walk'):
            self.assertIn('data-md="%s"'%mode,HOME,
                          'the cards no longer link straight to the %r view'%mode)

    def test_a_card_link_can_name_the_view_it_wants(self):
        # D170: a card that names no view opens the full analysis.
        self.assertIn('S.mode=b.dataset.md||"dash"',TEMPLATE)
        self.assertIn('S.tab=b.dataset.t||"overview"',TEMPLATE)

    def test_the_counts_leave_out_what_the_page_says_is_not_a_finding(self):
        """The measure's own tabs exclude drafting notes, so the card must too, or they disagree."""
        self.assertIn('A.findings.filter(function(f){return!f.note})',HOME)

    def test_the_counts_are_never_written_down(self):
        """A number typed into the page is a number that goes stale the next time the work changes."""
        for n in ('332','331','13,670','111','30 findings','33 findings'):
            self.assertNotIn(n,HOME,'the front page has %r written into it rather than counted'%n)
        for live in ('KB.length','COI.types.length','STD.length','SRC.length'):
            self.assertIn(live,HOME,'the front page no longer counts %s for itself'%live)

    def test_it_says_what_it_will_not_do(self):
        self.assertIn('takes no position on the policy and gives no verdict',HOME)


class TheUploadIsMarkedAsNotWorking(unittest.TestCase):
    """It can be reached and it does not do what the examples show, so it says so twice."""

    def test_in_the_navigation(self):
        self.assertIn('Analyze a measure<span class="badge">Soon</span>',TEMPLATE)

    def test_and_on_the_front_page(self):
        self.assertIn('Coming soon',HOME)
        self.assertIn('not live yet',HOME)

    def test_it_says_it_is_coming_and_not_only_that_it_is_missing(self):
        """D91 replaced the wording these two tests were written for.

        Under D88 the front page described what pasting a bill did do, because it did something.
        D91 stopped the upload altogether on this site, so there is nothing partial left to
        describe, and the promise that it is coming is what has to survive instead.
        """
        self.assertIn('It will be soon',HOME)
        self.assertNotIn('Paste a bill today',HOME)


class TheCardLineIsHeldToTheSameStandard(unittest.TestCase):
    """The one line on each card is data, gated like every other line the tool shows."""

    def test_every_measure_has_one(self):
        for name in MEASURES:
            A=json.loads(read('demo','analysis',name+'.json'))
            self.assertTrue(A['cls'].get('card','').strip(),'%s has no card line'%name)

    def test_it_is_written_twice_over_for_both_readers(self):
        for name in MEASURES:
            for level in ('pro','plain'):
                S=json.loads(read('demo','style','%s.%s.json'%(name,level)))
                self.assertIn('cls.card',S,'%s has no %s card line, so the gate never sees it'%(name,level))

    def test_the_style_gate_knows_the_key_is_reader_facing(self):
        self.assertIn("'card'",read('demo','style','flatten.py'),
                      'flatten.py does not list card, so the line would never be checked')

    def test_the_page_shows_the_line_from_the_data(self):
        self.assertIn('A.cls.card',HOME)


class BothBuildsAreWholeDocuments(unittest.TestCase):
    """One constant, used twice, so the standalone file and the published site cannot drift."""

    PAGES=(('demo','legislative-red-team.html'),('public-site','index.html'))

    def test_the_head_is_defined_once(self):
        self.assertIn('HEAD=(',read('demo','build.py'))
        self.assertIn('from build import build_data,HEAD',read('demo','make_site.py'))

    def test_each_page_starts_with_a_doctype(self):
        for parts in self.PAGES:
            self.assertTrue(read(*parts).startswith('<!doctype html>'),
                            '%s has no doctype, so a browser renders it in quirks mode'%'/'.join(parts))

    def test_each_page_declares_its_character_set(self):
        for parts in self.PAGES:
            self.assertIn('<meta charset="utf-8">',read(*parts),
                          '%s leans on the server sending a character set'%'/'.join(parts))

    def test_each_page_declares_a_viewport(self):
        for parts in self.PAGES:
            self.assertIn('name="viewport"',read(*parts),
                          '%s lays itself out at 980 pixels on a phone'%'/'.join(parts))

    def test_the_character_set_is_declared_once(self):
        for parts in self.PAGES:
            self.assertEqual(read(*parts).count('<meta charset'),1,
                             '%s declares its character set more than once'%'/'.join(parts))


class TheNavigationFitsANarrowScreen(unittest.TestCase):
    """Fault six of the front page review, fixed on the project lead's word.

    The navigation used to wrap onto three rows on a phone, so the header took 181 pixels of an
    812 pixel screen before the headline. It is one sliding row now: 145 pixels on a phone, 106 on
    a tablet where it shares a row with the reading level, and untouched above 900 pixels wide.
    Nothing was hidden or removed to get there.
    """

    # There is more than one narrow-screen block in the stylesheet, so take all of them.
    NARROW='\n'.join(re.findall(r'@media \(max-width:900px\)\{(.*?)\n\}',TEMPLATE,re.S))

    def test_the_row_slides_rather_than_wrapping(self):
        self.assertIn('flex-wrap:nowrap',self.NARROW)
        self.assertIn('overflow-x:auto',self.NARROW)

    def test_the_labels_are_not_cut_to_ellipses(self):
        """Without this the pills shrink to fit the row and every label is cut, which was worse."""
        self.assertIn('.picker>*{flex:none;max-width:none;overflow:visible}',self.NARROW)

    def test_the_row_can_share_with_the_reading_level_where_there_is_room(self):
        """A basis rather than a full row, so it sits beside the reading level on a tablet."""
        self.assertIn('.picker{flex:1 1 240px',self.NARROW)
        self.assertNotIn('.brand,.picker{flex:1 1 100%}',TEMPLATE)
        self.assertIn('.brand{flex:1 1 100%}',self.NARROW)

    def test_nothing_was_taken_out_of_the_navigation_to_make_it_fit(self):
        for label in ('Home','Analyze a measure','Examples','Knowledge base','Take the tour'):
            self.assertIn('>'+label,TEMPLATE,'%r is no longer in the navigation'%label)


class TheDemoKeepsItsOwnComponents(unittest.TestCase):
    """The front page's count pills were briefly named .chip, which restyled six other places."""

    def test_the_count_pills_have_a_name_of_their_own(self):
        self.assertIn('.excount{',TEMPLATE)
        self.assertNotIn('.chip.crit{',TEMPLATE,'the front page is restyling the demo\'s own chips again')


if __name__=='__main__':
    unittest.main()
