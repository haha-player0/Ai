import unittest
from activity import FeedSession
from context_features import route
from field import review
import deepfocus as d
from public_model import representation,decisions


class RedesignTests(unittest.TestCase):
    def test_hide_route(self):
        self.assertEqual(route('https://example.com/shorts/123?name=store#news'),'pathshorts')
        self.assertEqual(route('example.com/abc/user-7?q=/watch'),'')
    def test_candidate(self):
        specs=d.candidate_specs()
        for task in d.LABELS:
            m=d.deployed(task,specs)
            raw=['Please help! What can I do?','Produk baru']
            urls=['example.com/templates','example.com/store']
            h=list(map(d.host,urls)) if task=='halaman' else ['','']
            x=[representation(t,v,d.clean,d.BASE,d.enrich) for t,v in zip(raw,h)]
            y,s=decisions(m,x,h,raw,urls)
            for i in range(2):
                k,score=d.predict(m,raw[i],urls[i])
                self.assertEqual(k,d.LABELS[task][y[i]])
                self.assertAlmostEqual(score,s[i])
    def test_safety_floor(self):
        m=d.deployed('pesan',d.candidate_specs())
        self.assertEqual(d.policy('pesan',d.N,.6,'Belajar',text='The lecture is over',bundle=m),'Kirim')
        self.assertEqual(d.policy('pesan',d.N,.99,'Belajar',priority=True,bundle=m),'Kirim')
        self.assertEqual(d.policy('pesan',d.N,.6,'Belajar',text='Promo toko',bundle=m),'Tahan')
    def test_recovery(self):
        feed=FeedSession()
        def send(seq,total,kind='move'):
            return feed.apply(dict(platform='YouTube',activity='Shorts',seq=seq,manual_total=total,
                                   event=kind,item=str(seq)),1)
        send(1,0,'open')
        self.assertEqual(send(4,3)['count'],3)
        self.assertEqual(send(4,3)['count'],3)
        self.assertEqual(send(5,4)['action'],'Warn')
        self.assertEqual(send(7,6)['action'],'Restrict')
        with self.assertRaises(ValueError):send(9,-1)
    def test_no_inferred_moves_without_counter(self):
        feed=FeedSession()
        for i,kind in [(1,'open'),(8,'move')]:
            r=feed.apply(dict(platform='TikTok',activity='For You',seq=i,event=kind,item=str(i)),0)
        self.assertEqual(r['count'],1)
    def test_review(self):
        m=dict(accuracy=1.,participant_bootstrap95=[1.,1.],classes={'x':dict(n=10)})
        blocks=review('scroll',dict(model=m,action=m),[dict(participant=i) for i in range(12)])
        self.assertIn('trace replay cannot validate device capture',blocks)
