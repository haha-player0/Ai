from pathlib import Path
import json
import subprocess
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import deepfocus as d
import page_inference as net


class NeuralTest(unittest.TestCase):
    @unittest.skipUnless((Path(__file__).parent/'extension/page_data.js').is_file(), 'Optional local weights absent')
    def test_browser_parity(self):
        rows = [['Catatan kuliah', 'example.org', 'https://example.org/learn'],
                ['New shoes', 'my-shop.net', 'https://my-shop.net/catalog']]
        result = json.loads(subprocess.check_output(['node', 'nn_browser.mjs'],
                            text=True, input=json.dumps(rows)))
        for (title, _, url), pred in zip(rows, result, strict=True):
            label, score = net.page(title, url)
            self.assertEqual(d.LABELS['halaman'][pred[2]], label)
            self.assertAlmostEqual(pred[3], score, places=5)

    def test_guard(self):
        risky = next(k for k in d.LABELS['halaman']
                     if d.policy('halaman', k, 1., 'Belajar') == 'Blokir')
        with patch.object(net, 'page', return_value=(risky, 1.)), \
             patch.object(d, 'predict', return_value=(d.E, .95)):
            self.assertEqual(net.advise([SimpleNamespace(hosts={})], 'Kuliah',
                             'https://example.org', 'Belajar'), (d.E, .95, True))
