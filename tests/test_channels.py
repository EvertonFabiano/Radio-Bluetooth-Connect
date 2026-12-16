import unittest,tempfile
from pathlib import Path
from uv32studio import channels

ROW={'Canal':'1','Nome':'Test','RX_MHz':'146.52','TX_MHz':'','CTCSS_TX':'','CTCSS_RX':'','Modo':'NFM'}
class ChannelsTests(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.csv';channels.save(p,[ROW]);self.assertEqual(channels.load(p)[0]['RX_MHz'],'146.52000');self.assertEqual(channels.load(p)[0]['TX_MHz'],'')
    def test_duplicate(self):
        with self.assertRaises(ValueError):channels.validate([ROW,ROW])
    def test_invalid(self):
        for change in ({'RX_MHz':'NaN'},{'Canal':'0'},{'Modo':'bad'},{'RX_MHz':'1.123456'},{'CTCSS_RX':'500'}):
            with self.assertRaises(ValueError):channels.normalize(ROW|change)
