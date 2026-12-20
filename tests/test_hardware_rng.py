import unittest
from game import hardware_rng as hw
from game import starfield

class HardwareRNGTests(unittest.TestCase):
    def test_independent_stage_model(self):
        # 24 physical stages; last one is not in the feedback loop.
        stages=[0]*24
        s=0
        for n in range(10000):
            bus=sum(stages[i] << (15-i) for i in range(8,16))
            self.assertEqual(hw.output(s),bus)
            self.assertEqual(s,sum(stages[i]<<i for i in range(23)))
            stages=[1 ^ stages[4] ^ stages[22]]+stages[:-1]
            s=hw.step(s)
            if n%97==0:self.assertEqual(hw.advance(0,n+1),s)
    def test_full_period(self):
        s=0
        for n in range(1,hw.PERIOD+1):
            s=hw.step(s)
            if s==0:break
        self.assertEqual(n,8388607)
        self.assertEqual(s,0)
        self.assertEqual(hw.advance(0,n),0)
    def test_jump(self):
        for s in (0,1,0x345678,hw.MASK):
            for a,b in ((12,531),(100000,3024000),(2**40,2**32)):
                self.assertEqual(hw.advance(hw.advance(s,a),b),hw.advance(s,a+b))
    def test_reset_and_read(self):
        r=hw.HardwareRNG()
        self.assertEqual(r.read(100),0)
        r.write_reset(0x80,100)
        self.assertEqual(r.read(101),0)
        self.assertEqual(r.read(109),hw.output(hw.advance(0,9)))
        self.assertEqual(r.read(109),r.read(109))
        r.write_reset(0,200)
        self.assertEqual(r.read(10000),0)
        r.write_reset(0x80,10000)
        self.assertEqual(r.read(10009),hw.output(hw.advance(0,9)))
    def test_star_init(self):
        self.assertEqual(hw.star_words(0x12,0x34,0x56,0x78),(0x1234,0x56a8,0x7870))
        r=hw.HardwareRNG();r.write_reset(128,0)
        records=hw.initial_words(r,1000)
        self.assertEqual(len(records),50)
        self.assertEqual(r.clock,1000+49*142+96)
        self.assertEqual(records[0],hw.star_words(*(hw.output(hw.advance(0,1000+t)) for t in (0,10,52,96))))
    def test_star_seek(self):
        reference=starfield.points(500)
        starfield.points(0);starfield.points(250)
        starfield.points.cache_clear()
        self.assertEqual(starfield.points(500),reference)
        self.assertEqual(len(starfield.points(0)),50)

if __name__=='__main__':unittest.main()
