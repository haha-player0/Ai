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
