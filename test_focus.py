from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import deepfocus as d

class Checks(unittest.TestCase):
    def test_priority(self):
        for mode in d.MODES:
            for flags in [(True,False),(False,True)]:
                self.assertEqual(d.policy('pesan',d.N,.98,mode,*flags),'Kirim')
            self.assertEqual(d.policy('pesan',d.U,.4,mode),'Kirim')
            self.assertEqual(d.policy('halaman',d.S,.3,mode),'Izinkan')
    def test_modes(self):
        for task,cls,mode,action in [('pesan',d.P,'Belajar','Tahan'),('halaman',d.V,'Nonton','Izinkan'),
                                      ('halaman',d.S,'Riset','Blokir'),('halaman',d.B,'Istirahat','Izinkan'),
                                      ('halaman',d.O,'Riset','Peringatkan')]:
            self.assertEqual(d.policy(task,cls,.95,mode),action)
    def test_privacy(self):
        out=d.clean('Dini tlp 08123456789 hari ini jam 09:30 https://test.com',d.BASE,['Dini'])
        self.assertEqual(out,'nama telepon angka hariini jam penandajam tautan')
    def test_threshold(self):
        self.assertEqual(d.decide(d.np.array([[.31,.50,.19]]),d.np.array([d.U,d.P,d.N]),.30)[0],d.U)
    def test_data(self):
        with TemporaryDirectory() as name:
            root=Path(name)
            (root/'kamus.csv').write_text('slang,formal\ngw,saya\n')
            d.templates(root)
            for task in d.LABELS:
                data=d.demo(task)
                path=root/(task+'.csv')
                data.to_csv(path,index=False)
                with self.assertRaises(ValueError): d.load_data(task,root)
                data.assign(consent=1).to_csv(path,index=False)
                if task=='pesan':
                    sms=data.iloc[:1].assign(text='promo sms hadiah',group='old')
                    sms.to_csv(root/'sms.csv',index=False)
                tr,val,test=d.partition(d.load_data(task,root)[0])
                self.assertFalse(set(tr.x)&set(test.x))
                self.assertTrue(test.source.eq('responden').all())
                self.assertTrue(val.source.eq('responden').all())
                self.assertEqual(set(test.final),set(d.LABELS[task]))
                if task=='pesan': self.assertIn('sms',tr.source.values)
if __name__=='__main__': unittest.main()
