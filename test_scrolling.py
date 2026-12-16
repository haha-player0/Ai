import unittest
from scrolling import train_scroll,check_session

class ScrollingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model,cls.stats=train_scroll()

    def test_split(self):
        self.assertEqual(self.stats['split'],[1050,225,225])
        self.assertEqual(sum(map(sum,self.stats['reminder_matrix'])),225)

    def test_reminder(self):
        self.assertTrue(check_session(self.model,45,35,True,50,'social')['remind'])
        self.assertFalse(check_session(self.model,2,1,False,2,'messaging')['remind'])

    def test_invalid(self):
        for args in [(0,1,True,2,'social'),(1,81,False,1,'news'),(1,0,True,1,'unknown')]:
            with self.assertRaises(ValueError):
                check_session(self.model,*args)

class PersonalTests(unittest.TestCase):
    def test_goal_and_followup(self):
        model,_=train_scroll()
        a=check_session(model,3,1,False,1,'social',limit=3)
        self.assertTrue(a['limit_reached'] and a['remind'])
        self.assertEqual(a['followup'],0)
        for app in ['video','social','news','messaging']:
            self.assertEqual(check_session(model,20,2,False,1,app,limit=15)['followup'],
                             30 if app in ('social','video') else 0)

    def test_personal(self):
        import scrolling as sc
        rows=[dict(sc.inputs(60,40,True,50,'social'),label='doomscrolling'),
              dict(sc.inputs(3,1,False,2,'news'),label='normal')]*30
        self.assertIsNone(sc.personal_model(rows[:59])[0])
        self.assertIsNone(sc.personal_model(rows[::2]*2)[0])
        self.assertIsNotNone(sc.personal_model(rows)[0])
        flipped=[dict(row,label='normal' if row['label']=='doomscrolling' else 'doomscrolling')
                 for row in rows[45:]]
        self.assertIsNone(sc.personal_model(rows[:45]+flipped)[0])
