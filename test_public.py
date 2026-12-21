import unittest
import deepfocus as d
from public_model import decisions,representation,english,incident


class PublicInference(unittest.TestCase):
    def test_portable(self):
        texts=['Tolong hubungi ambulans','Can you check my exercise?','Diskon produk','Help center']
        self.assertEqual([english(t) for t in texts[:2]],[False,True])
        for task in d.LABELS:
            model=d.deployed(task)
            hosts=['unknown.test' if task=='halaman' else '']*len(texts)
            x=[representation(t,h,d.clean,d.BASE,d.enrich) for t,h in zip(texts,hosts)]
            labels,scores=decisions(model,x,hosts,texts)
            for t,h,y,s in zip(texts,hosts,labels,scores):
                label,score=d.predict(model,t,h)
                self.assertEqual(label,d.LABELS[task][y])
                self.assertAlmostEqual(score,s)
                self.assertTrue(0<=s<=1)
            self.assertEqual(d.predict(model,''),('Tidak dikenal',0.))

    def test_safety(self):
        self.assertFalse(incident('simulasi petugas medis'))
        self.assertTrue(incident('kartu saya ada transaksi tanpa izin'))
        self.assertEqual(d.policy('pesan',d.N,.99,'Belajar',call=True),'Kirim')
        self.assertEqual(d.policy('halaman',d.B,.54,'Belajar'),'Izinkan')
