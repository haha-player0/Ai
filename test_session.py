"""Integration tests for the proposal. No participant records or external services."""
import sqlite3
import unittest
from unittest.mock import patch
import app
import deepfocus as d


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.execute('CREATE TABLE events(id,session,seconds,mode,task,label,score,action,correction)')
        for item in (patch.object(app,'db',self.db),patch.object(app,'sessions',{}),
                     patch.object(app,'models',{'pesan':None,'halaman':None},create=True)):
            item.start()
            self.addCleanup(item.stop)
        self.sid=self.send(0,'start',mode='Belajar',minutes=20,break_minutes=5)['sid']

    def send(self,t,op,label=d.S,**kw):
        with patch('app.time.monotonic',return_value=t),patch('app.df.predict',return_value=(label,.98)):
            return app.process(dict(op=op,sid=getattr(self,'sid',''),**kw))

    def test_budget(self):
        self.assertEqual(self.send(60,'break')['pause'],300)
        with self.assertRaises(ValueError):self.send(70,'break')
        self.assertEqual(self.send(90,'halaman',text='feed',domain='example.org')['action'],'Izinkan')
        self.assertEqual(self.send(180,'resume')['budget'],180)
        self.assertEqual(self.send(210,'break')['pause'],180)
        self.assertEqual(self.send(390,'halaman',text='feed',domain='example.org')['action'],'Blokir')
        with self.assertRaises(ValueError):self.send(400,'break')
        self.assertEqual(self.send(420,'status')['longest'],60)

    def test_summary(self):
        self.assertEqual(self.send(60,'pesan',d.N,text='promo')['action'],'Tahan')
        self.assertEqual(self.send(120,'pesan',d.N,text='promo',priority=True)['action'],'Kirim')
        page=self.send(180,'halaman',text='feed',domain='example.org')
        self.assertTrue(self.send(200,'correct',id=page['id'],value='Override')['saved'])
        self.send(240,'break')
        self.send(540,'halaman',text='feed',domain='example.org')
        r=self.send(1200,'status')
        self.assertEqual((r['held'],r['sent'],r['outside'],r['fi'],r['longest']),(1,1,2,9,660))
        with self.assertRaises(ValueError):self.send(1201,'pesan',text='end')

    def test_modes(self):
        for mode in d.MODES:
            self.sid=self.send(0,'start',mode=mode,minutes=2)['sid']
            self.assertEqual(self.send(1,'pesan',d.N,text='tes',call=True)['action'],'Kirim')
            self.assertEqual(self.send(2,'halaman',d.V,text='film',domain='example.org')['action'],
                             'Izinkan' if mode in ('Nonton','Istirahat') else 'Blokir')
            self.assertEqual(self.send(10,'end')['left'],0)
