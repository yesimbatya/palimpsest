"""Checks for the separate Kaspi analyst note."""
import os
from decimal import Decimal as D
from pathlib import Path
import unittest
from scripts import verify_kaspi as v

class FeeBridge(unittest.TestCase):
    def test_same_period_comparison(self):
        b = v.read_manifest()[1]
        c = v.CURRENT
        self.assertEqual(c['transaction']-b['transaction'],4663)
        self.assertEqual(c['membership']-b['membership'],344)
        self.assertEqual(c['fees'],c['transaction']+c['membership'])
        self.assertEqual(c['fees']-b['fees'],5007)
        self.assertEqual(round((D(c['fees'])/b['fees']-1)*100,2),D("3.77"))
        self.assertEqual(round(D('126.44')/12300*100,2),D("1.03"))

    @unittest.skipUnless(os.getenv("PAL_KASPI_ANNEX"),"Optional original K6")
    def test_later_three_month_column(self):
        raw=(Path(os.environ['PAL_KASPI_ANNEX'])/'K6.htm').read_bytes()
        self.assertEqual(v.extract(raw,('three months ended','30 september','2026')),v.CURRENT)
        with self.assertRaises(ValueError):
            v.extract(raw,('three months ended','30 september','2027'))
