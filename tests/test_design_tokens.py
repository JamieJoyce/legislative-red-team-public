"""Design tokens: the generated files are current, and every color pair meets its contrast floor."""
import os,sys,unittest
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(ROOT,'tools'))
import build_tokens as b

class GeneratedFiles(unittest.TestCase):
    def test_css_and_ts_match_tokens_json(self):
        for name,text in b.outputs().items():
            cur=open(os.path.join(b.D,name),encoding='utf-8').read()
            self.assertEqual(cur,text,name+' is out of date. Run python3 tools/build_tokens.py')

class Contrast(unittest.TestCase):
    """WCAG 2.2 AA: 4.5 to 1 for text, 3 to 1 for non-text marks (roadmap M2, step 11)."""
    def setUp(self): self.T=b.load()
    def test_known_ratios(self):
        self.assertAlmostEqual(b.contrast('#000000','#ffffff'),21.0,places=1)
        self.assertAlmostEqual(b.contrast('#ffffff','#ffffff'),1.0,places=2)
    def test_every_pair_in_every_theme(self):
        C=self.T['contrast'];bad=[]
        for th,t in self.T['themes'].items():
            for s in('ground','sheet'):
                bg=t[s]['bg']
                for k in C['text']:
                    if b.contrast(t[s][k],bg)<4.5: bad.append('%s %s %s on bg: %.2f < 4.5'%(th,s,k,b.contrast(t[s][k],bg)))
                for k in C['non-text']:
                    if k in t[s] and b.contrast(t[s][k],bg)<3: bad.append('%s %s %s on bg: %.2f < 3'%(th,s,k,b.contrast(t[s][k],bg)))
                if b.contrast(t[s]['primary-fg'],t[s]['primary-bg'])<4.5: bad.append('%s %s primary button text'%(th,s))
                if b.contrast(t[s]['primary-bg'],bg)<3: bad.append('%s %s primary button against its surface'%(th,s))
            for k in C['status-on-sheet']:
                for name,bg in(('sheet',t['sheet']['bg']),('tag',t['status-color']['tag-bg'])):
                    if b.contrast(t['status-color'][k],bg)<4.5: bad.append('%s status %s on %s'%(th,k,name))
        self.assertEqual(bad,[])
    def test_both_themes_define_the_same_tokens(self):
        d,l=self.T['themes']['dark'],self.T['themes']['light']
        for part in('ground','sheet','status-color','shadow'): self.assertEqual(sorted(d[part]),sorted(l[part]),part)

if __name__=='__main__': unittest.main()
