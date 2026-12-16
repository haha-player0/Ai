import unittest
from activity import FeedSession,replay,SHORTS,CATALOG
from evaluate import scroll_eval
from benchmark_context import CASES,FAULTS

class ActivityTest(unittest.TestCase):
    def test_boundaries(self):
        for app,feature in SHORTS.items():
            for n,target in enumerate(['Allow']*4+['Warn']*2+['Restrict']*3):
                self.assertEqual(replay(app,feature,'m'*n)['action'],target)

    def test_non_feed(self):
        for app,features in CATALOG.items():
            for f in features:
                if f!=SHORTS[app]:
                    self.assertEqual(replay(app,f,'mggma'*150)['action'],'Allow')

    def test_regression(self):
        for key,app,f,events,expected,*_ in CASES:
            with self.subTest(key=key):
                self.assertEqual(replay(app,f,events)['action'],expected)

    def test_lock_and_expiry(self):
        session=FeedSession()
        def send(n,event='move',now=0,f='Reels'):
            return session.apply(dict(platform='Instagram',activity=f,seq=n,item=str(n),event=event),now)
        send(1,'open')
        for n in range(2,8):r=send(n)
        self.assertEqual(r['remaining'],120)
        self.assertEqual(send(8,'stop',1)['action'],'Restrict')
        self.assertEqual(send(9,'open',2,'Melihat profil')['action'],'Allow')
        self.assertEqual(send(10,'open',3)['action'],'Restrict')
        self.assertEqual(send(11,now=119.9)['count'],6)
        self.assertEqual(send(12,'status',120)['action'],'Allow')
        self.assertEqual(send(13,now=121)['count'],1)

    def test_ack_and_duplicates(self):
        session=FeedSession()
        def move(i,event='move'):
            return session.apply(dict(platform='TikTok',activity='For You',event=event,item=str(i),seq=i),0)
        move(1,'open')
        for i in [2,2,3,2,4,5]:r=move(i)
        self.assertEqual(r['count'],4)
        self.assertEqual(move(6,'stop')['action'],'Allow')
        self.assertEqual(move(7,'open')['count'],0)
        self.assertEqual(replay('TikTok','For You','mggmadmdd')['count'],3)

    def test_field_errors(self):
        rows=[dict(platform=p,activity=f,events=e,expected=y,final=int(y!='Allow')) for _,p,f,e,y,_ in FAULTS]
        result=scroll_eval(rows)
        self.assertEqual(result['errors'],[2,3,4,5])
        self.assertEqual(result['model']['correct'],3)

    def test_invalid(self):
        with self.assertRaises(ValueError):replay('Instagram','Shorts','mmmm')
        with self.assertRaises(ValueError):replay('Instagram','Reels','++++')
