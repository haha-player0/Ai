import unittest
from pathlib import Path
from respondent_data import groups,sanitize,partition,ROOT
from research_eval import inputs
import pandas as pd

class ResearchChecks(unittest.TestCase):
    def test_mask(self):
        self.assertEqual(sanitize('mail test@example.org or 085555555555 https://example.org'),'mail LINK or NUMBER LINK')
    def test_templates(self):
        g=groups(['please call me','please call me','pay your bills'])
        self.assertEqual(g[0],g[1])
        self.assertNotEqual(g[0],g[2])
    def test_group_integrity(self):
        df=pd.DataFrame({'group':[i//2 for i in range(3000)]})
        df['s']=partition(df)
        self.assertEqual(df.groupby('group').s.nunique().max(),1)
        self.assertEqual((df.s=='test').sum(),1500)
    @unittest.skipUnless((ROOT/'messages_1500.csv').exists(),'Local research sample only')
    def test_snapshot(self):
        a,b,t,w=inputs()
        self.assertEqual([len(x) for x in [a,b,t,w]],[2895,700,1500,1200])
        self.assertTrue(set(t.group).isdisjoint(a.group))
        self.assertEqual(w.category_proxy.nunique(),1)
