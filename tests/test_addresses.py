"""One address per page, and every address leads back to the page it names.

Decision D86 (project lead, November 17, 2026) asked for a unique, shareable address for every
page of the demo: each measure's step by step, one page summary and full analysis, every tab
inside the full analysis, every knowledge base tab, and the front page.

Two kinds of check are here, and they guard different failures.

The structural checks read `demo/template.html` as text and hold every mode, tab and knowledge
base tab the interface offers to having an address. They are the ones that matter in a year: a
tab added to `TABS` with no entry in `ADDR_TAB` would otherwise be reachable by clicking and
unreachable by link, which is the exact failure this work was done to remove.

The round trip check runs the page's own address code in node and holds every page to surviving
the journey state to address and back. It is skipped where node is absent, because
`tools/check.py` promises to need nothing but Python and git. Continuous integration has node, so
the check runs there.
"""
import json,os,re,shutil,subprocess,unittest

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_PATH=os.path.join(ROOT,'demo','template.html')
with open(TEMPLATE_PATH,encoding='utf-8') as h: TEMPLATE=h.read()
MEASURES=sorted(n[:-5] for n in os.listdir(os.path.join(ROOT,'demo','analysis')) if n.endswith('.json'))


def addr_map(name):
    """The address list called name, as a dict, read out of the template."""
    m=re.search(r'\bvar %s=\{(.*?)\};'%re.escape(name),TEMPLATE)
    assert m,'%s is not in demo/template.html'%name
    out={}
    for pair in re.finditer(r'"?([A-Za-z_][A-Za-z0-9_]*)"?:"([^"]*)"',m.group(1)):
        out[pair.group(1)]=pair.group(2)
    return out


ADDR_MODE=addr_map('ADDR_MODE')
ADDR_TAB=addr_map('ADDR_TAB')
ADDR_LIB=addr_map('ADDR_LIB')


def listed(var_name):
    """The keys of a [[key,label],...] list in the template, such as MODES or TABS."""
    m=re.search(r'\b%s=\[(.*?)\];'%re.escape(var_name),TEMPLATE)
    assert m,'%s is not in demo/template.html'%var_name
    return [x.group(1) for x in re.finditer(r'\["([a-z]+)",',m.group(1))]


def library_tabs():
    """The knowledge base tabs, read from the list libHTML builds its pills from."""
    m=re.search(r'function libHTML\(\)\{\s*var tabs=\[(.*?)\];',TEMPLATE,re.S)
    assert m,'the knowledge base tab list is not in demo/template.html'
    return [x.group(1) for x in re.finditer(r'\["([a-z]+)",',m.group(1))]


class EveryViewHasAnAddress(unittest.TestCase):
    """A view the reader can reach by clicking must be reachable by address."""

    def test_every_mode(self):
        for mode in listed('MODES'):
            self.assertIn(mode,ADDR_MODE,'the %r view has no address in ADDR_MODE'%mode)

    def test_every_tab(self):
        for tab in listed('TABS'):
            self.assertIn(tab,ADDR_TAB,'the %r tab has no address in ADDR_TAB'%tab)

    def test_every_library_tab(self):
        for tab in library_tabs():
            self.assertIn(tab,ADDR_LIB,'the %r knowledge base tab has no address in ADDR_LIB'%tab)

    def test_no_address_names_a_view_that_is_gone(self):
        modes,tabs,libs=listed('MODES'),listed('TABS'),library_tabs()
        for key in ADDR_MODE: self.assertIn(key,modes,'ADDR_MODE names %r, which is not a view'%key)
        for key in ADDR_TAB: self.assertIn(key,tabs,'ADDR_TAB names %r, which is not a tab'%key)
        for key in ADDR_LIB: self.assertIn(key,libs,'ADDR_LIB names %r, which is not a tab'%key)


class AddressWordsAreUsable(unittest.TestCase):
    """An address is typed, read aloud and pasted into a message, so it stays plain."""

    def test_each_list_has_no_repeats(self):
        for name,m in (('ADDR_MODE',ADDR_MODE),('ADDR_TAB',ADDR_TAB),('ADDR_LIB',ADDR_LIB)):
            words=[w for w in m.values() if w]
            self.assertEqual(len(words),len(set(words)),'%s uses one word for two views'%name)

    def test_words_are_lower_case_letters_and_hyphens(self):
        for name,m in (('ADDR_MODE',ADDR_MODE),('ADDR_TAB',ADDR_TAB),('ADDR_LIB',ADDR_LIB)):
            for key,word in m.items():
                self.assertTrue(re.match(r'^[a-z0-9]+(-[a-z0-9]+)*$',word),
                                '%s[%r] is %r, which needs escaping in an address'%(name,key,word))

    def test_no_word_is_an_internal_name(self):
        """The reader sees these. 'roles' and 'two' are ours; 'conflicts' and 'two-sided' are theirs."""
        for key,word in list(ADDR_TAB.items())+list(ADDR_LIB.items()):
            if key in ('roles','two','rules','types','questions','findings'):
                self.assertNotEqual(key,word,'the address for %r is still the internal name'%key)


class TheAddressIsKeptInStep(unittest.TestCase):
    """The address is written in one place and read in one place, and nowhere else."""

    def test_render_writes_the_address(self):
        self.assertIn('function render(){\n  setAddr();',TEMPLATE,
                      'render() no longer writes the address, so views would stop being linkable')

    def test_stepping_replaces_rather_than_piles_up(self):
        self.assertIn('S.wstep[m.analysis.id]=i;setAddr(true);',TEMPLATE,
                      'walkGo() no longer updates the address as the reader steps through')

    def test_nothing_else_writes_the_hash(self):
        writes=re.findall(r'location\.hash\s*=',TEMPLATE)
        self.assertEqual(len(writes),1,'the address is written in %d places; it belongs in setAddr() only'%len(writes))

    def test_an_address_from_the_reader_is_replaced_and_not_pushed(self):
        """Held as text too, because the behavioural check above needs node and this does not."""
        self.assertIn('if(replace||ADDR_FROM_BAR||!h)',TEMPLATE,
                      'setAddr() no longer replaces an address the reader supplied, so back would stall')
        self.assertIn('ADDR_FROM_BAR=true;try{render()}finally{ADDR_FROM_BAR=false}',TEMPLATE)

    def test_a_refused_address_is_put_back(self):
        self.assertIn('{setAddr(true);return}',TEMPLATE,
                      'goHash() no longer restores the address when it refuses one')

    def test_the_tour_still_knows_a_reader_arrived_without_an_address(self):
        self.assertIn('var ADDR_ARRIVED=(location.hash||"").replace(/^#/,"");',TEMPLATE)
        self.assertIn('&&!ADDR_ARRIVED)',TEMPLATE,
                      'the tour must read the arrival address, not the address render() has written')


HARNESS=r'''
var S={view:"home",level:"plain",tab:"overview",sel:null,hard:false,mob:"text",fKind:"",fFam:"",libTab:"patterns",wstep:{},mode:"walk",live:null};
var M={};MEASURES.forEach(function(v){M[v]={analysis:{id:v}}});
var ops=[],_hash="";
var location={pathname:"/",search:"",
  get hash(){return _hash},
  set hash(v){_hash=v?(String(v).charAt(0)==="#"?String(v):"#"+v):"";ops.push("push")}};
var history={replaceState:function(a,b,url){var i=String(url).indexOf("#");_hash=i<0?"":String(url).slice(i);ops.push("replace")}};
var window={addEventListener:function(){}};
function render(){setAddr()}
__BLOCK__
function state(){var o={view:S.view};
  if(S.view==="library")o.libTab=S.libTab;
  else if(M[S.view]){o.mode=S.mode;if(S.mode==="dash")o.tab=S.tab;if(S.mode==="walk")o.step=S.wstep[S.view]||0}
  return o}
function put(c){S.view=c.view;S.libTab=c.libTab||"patterns";S.mode=c.mode||"walk";S.tab=c.tab||"overview";
  S.wstep={};if(c.view&&M[c.view])S.wstep[c.view]=c.step||0}
var cases=[];
MEASURES.forEach(function(v){Object.keys(ADDR_MODE).forEach(function(md){
  if(md==="dash")Object.keys(ADDR_TAB).forEach(function(tb){cases.push({view:v,mode:md,tab:tb})});
  else if(md==="walk")[0,1,9].forEach(function(i){cases.push({view:v,mode:md,step:i})});
  else cases.push({view:v,mode:md})})});
Object.keys(ADDR_LIB).forEach(function(lt){cases.push({view:"library",libTab:lt})});
cases.push({view:"home"});cases.push({view:"new"});
var trips=cases.map(function(c){put(c);var a=addrFor();var back=readAddr(a);
  var got=null;if(back){put(back);got=state()}
  return {want:c,addr:a,back:got}});
var old={};["","home","new","library","analyze"].concat(MEASURES).forEach(function(h){old[h]=readAddr(h)});
var junk={};["nope","saa/nope","saa/analysis/nope","library/nope","saa/summary/extra"].forEach(function(h){junk[h]=readAddr(h)});
/* An address the reader put in the bar, followed from a link, or arrived at by the back button.
   It is already an entry in their history, so honoring it must not add a second one. */
function fromBar(h){
  put({view:"saa",mode:"dash",tab:"missing"});S.level="plain";
  _hash="#saa/analysis/missing";_hash="#"+h;ops=[];
  goHash();
  return {hash:location.hash,ops:ops.slice(),view:S.view,mode:S.mode,tab:S.tab,level:S.level,libTab:S.libTab}}
var bar={};["saa","saa/analysis/wording","saa/nonsense","library","library/nope","efta/analysis/amendments"]
  .forEach(function(h){bar[h]=fromBar(h)});
console.log(JSON.stringify({trips:trips,old:old,junk:junk,bar:bar},null,1));
'''


def run_in_node():
    block_start=TEMPLATE.index('/* ---------- addresses ---------- */')
    block_end=TEMPLATE.index('window.addEventListener("hashchange",goHash);')
    block=TEMPLATE[block_start:block_end]
    script='var MEASURES=%s;\n'%json.dumps(MEASURES)+HARNESS.replace('__BLOCK__',block)
    out=subprocess.run([shutil.which('node'),'-e',script],capture_output=True,text=True,timeout=60)
    if out.returncode!=0: raise AssertionError('the address code failed in node:\n'+out.stderr[-3000:])
    return json.loads(out.stdout)


@unittest.skipUnless(shutil.which('node'),'node is absent, so the address code cannot be run here')
class EveryAddressLeadsBack(unittest.TestCase):
    """The page's own address code, run as the browser runs it."""

    @classmethod
    def setUpClass(cls):
        cls.r=run_in_node()

    def test_every_page_survives_the_round_trip(self):
        for trip in self.r['trips']:
            self.assertEqual(trip['back'],trip['want'],
                             'the address %r does not lead back to %r'%(trip['addr'],trip['want']))

    def test_every_page_has_its_own_address(self):
        seen={}
        for trip in self.r['trips']:
            want=trip['want']
            if want['view']=='home': continue
            self.assertTrue(trip['addr'],'%r has no address'%want)
            self.assertNotIn(trip['addr'],seen,
                             'the address %r is used by both %r and %r'%(trip['addr'],seen.get(trip['addr']),want))
            seen[trip['addr']]=want

    def test_the_front_page_is_the_bare_address(self):
        front=[t for t in self.r['trips'] if t['want']['view']=='home']
        self.assertEqual(front[0]['addr'],'','the front page should need no fragment')

    def test_the_count_is_every_view_of_every_measure(self):
        """Four measures, ten views each, ten knowledge base tabs, and the two plain pages."""
        views=len(ADDR_TAB)+2  # every tab of the full analysis, plus the summary and step by step
        self.assertEqual(len(ADDR_MODE),3)
        self.assertEqual(len(set(t['addr'] for t in self.r['trips'])),
                         len(MEASURES)*(views+2)+len(ADDR_LIB)+2,
                         'the number of distinct addresses is not one per page')

    def test_the_old_short_addresses_still_work(self):
        old=self.r['old']
        self.assertEqual(old['']['view'],'home')
        self.assertEqual(old['home']['view'],'home')
        self.assertEqual(old['new']['view'],'new','the old #new address must keep working')
        self.assertEqual(old['analyze']['view'],'new')
        self.assertEqual(old['library']['view'],'library')
        self.assertEqual(old['library']['libTab'],'patterns')
        for v in MEASURES:
            # D170: an address naming no view opens the full analysis.
            self.assertEqual(old[v],{'view':v,'mode':'dash','tab':'overview'},
                             'the old #%s address must still open that measure'%v)

    def test_an_address_naming_nothing_is_refused(self):
        """Refused, not quietly shown as some other page, which would lie about what is on screen."""
        for h,got in self.r['junk'].items():
            self.assertIsNone(got,'the address %r names no page and should be refused, got %r'%(h,got))


@unittest.skipUnless(shutil.which('node'),'node is absent, so the address code cannot be run here')
class AnAddressTheReaderSupplied(unittest.TestCase):
    """What happens when an address comes from the bar, a shared link or the back button.

    These two behaviours were wrong until a run in a real browser showed it, so they are held here.
    A short address such as #saa used to add a second history entry when it was rewritten to its
    full form, which left the back button walking on the spot. A refused address used to stay in
    the bar, naming one page while another was on screen.
    """

    @classmethod
    def setUpClass(cls):
        cls.r=run_in_node()

    def test_it_never_adds_a_second_history_entry(self):
        for h,got in self.r['bar'].items():
            self.assertNotIn('push',got['ops'],
                             'following the address %r adds a history entry, so the back button would stall'%h)

    def test_a_short_address_is_written_out_in_full(self):
        self.assertEqual(self.r['bar']['saa']['hash'],'#saa/analysis/overview')
        self.assertEqual(self.r['bar']['library']['hash'],'#library/patterns')

    def test_an_address_already_in_full_is_left_alone(self):
        got=self.r['bar']['saa/analysis/wording']
        self.assertEqual(got['hash'],'#saa/analysis/wording')
        self.assertEqual(got['ops'],[],'an address that needs no correction should not be rewritten')

    def test_a_refused_address_is_put_back_to_the_page_on_screen(self):
        for h in ('saa/nonsense','library/nope'):
            got=self.r['bar'][h]
            self.assertEqual(got['hash'],'#saa/analysis/missing',
                             'the address %r was refused but left in the bar, naming a page that is not on screen'%h)
            self.assertEqual(got['ops'],['replace'])

    def test_an_amendments_address_opens_the_professional_view(self):
        """The amendments tab exists in the professional view only, so its address asks for it."""
        got=self.r['bar']['efta/analysis/amendments']
        self.assertEqual(got['view'],'efta')
        self.assertEqual(got['tab'],'draft')
        self.assertEqual(got['level'],'pro','a plain language reader following this link would see the summary instead')


if __name__=='__main__':
    unittest.main()
