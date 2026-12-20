import unittest
from game import crawl, run, logo
class CrawlTests(unittest.TestCase):
    def test_states(self):
        self.assertEqual(len(crawl.STATES),285)
        self.assertEqual(crawl.STATES[0],(0,None,None,None,None,None,None))
        self.assertEqual(crawl.STATES[158],(158,143,127,111,95,79,63))
        self.assertEqual(crawl.STATES[159],(162,144,128,112,96,80,64))
        self.assertEqual(crawl.STATES[-1],(None,)*7)
        for i,t in enumerate(crawl.TIMES[:-1]):self.assertEqual(crawl.tick_at(t+1e-8),i)
    def test_hold(self):
        self.assertAlmostEqual(crawl.TIMES[159]-crawl.TIMES[158],8.387,places=3)
        self.assertEqual(crawl.tick_at(crawl.TIMES[158]+5),158)
        self.assertEqual(len(list(crawl.segments(158))),579)
    def test_overlap(self):
        self.assertEqual(len(run.scene(8,0).vecs),436)
        t=crawl.LOGO_OFFSET+.01
        self.assertEqual(len(run.scene(8,t).vecs),498)
        t=crawl.LOGO_OFFSET+crawl.TIMES[158]+.1
        self.assertEqual(len(run.scene(8,t).vecs),579)
        self.assertEqual(len(run.scene(9,crawl.TIMES[158]+.1).vecs),579)
        self.assertEqual(len(run.scene(8,crawl.LOGO_OFFSET+crawl.DURATION+.1).vecs),0)
