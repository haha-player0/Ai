import unittest
import deepfocus as d
import field
from evaluate import metrics
from signals import immediate_change

class EvaluationTests(unittest.TestCase):
    def test_unknown_is_error(self):
        r=metrics(['a','b','a'],['a','b','?'],['a','b'])
        self.assertEqual(r['correct'],2)
        self.assertEqual(r['unknown'],1)
        self.assertEqual(r['classes']['a']['fnr'],.5)

    def test_no_consent(self):
        with self.assertRaises(ValueError): field.check([dict(consent='0')],'pesan')

    def test_blind_scroll(self):
        row=dict(profile='worker',platform='TikTok',activity='For You',speed='40',duration='20',
                 unplanned='1',since_break='20',participant='P',consent='1',group='a',final='lost')
        with self.assertRaises(ValueError):field.check([row,dict(row,final='aligned')],'scroll')
        field.check([row,dict(row,group='b',final='aligned')],'scroll')

    def test_routing(self):
        self.assertEqual(d.policy('pesan',d.N,.97,'Belajar',text='Bapak pingsan di garasi'),'Kirim')
        self.assertTrue(immediate_change('meeting moved to another floor now'))
        self.assertFalse(immediate_change('jadwal kelas dipindahkan bulan depan'))
        self.assertEqual(d.policy('pesan',d.N,.97,'Belajar',text='voucher berakhir'),'Tahan')

    def test_sms_no_automatic_label(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp:
            src=Path(tmp)/'source.csv'
            src.write_text('Teks,label\ntes,1\ncontoh,2\n',encoding='utf8')
            out=Path(tmp)/'out.csv'
            d.prepare_sms(src,out)
            self.assertTrue(d.pd.read_csv(out).final.isna().all())

    def test_cluster_interval(self):
        rows=[dict(participant=p) for p in ('A','A','B','B')]
        self.assertEqual(field.clustered_interval(rows,[1,1,0,0]),[0.,1.])
        self.assertIsNone(field.clustered_interval(rows[:2],[1,1]))
