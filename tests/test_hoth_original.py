import unittest
from game import probe_motion as p, hoth_original as o, hoth

class OriginalHothTests(unittest.TestCase):
    def test_dispatch_tables(self):
        self.assertEqual([p.select_state(9,True,149,w,5) for w in range(4)],[4,8,9,10])
        self.assertEqual(p.select_state(4,False,20,0,5),9)
        self.assertEqual(p.select_state(9,True,20,0,-1),11)
        self.assertEqual(p.select_state(0,True,20,0,-1),0)
        self.assertEqual([p.select_state(9,True,150,0,5,n) for n in (0,26,52,77,103,128,154,180,205,231)],list(range(1,11)))
    def test_slot_scan(self):
        self.assertEqual(p.allocation_slot([True,False,True,False,False],5),1)
        self.assertIsNone(p.allocation_slot([True]*5,5))
        self.assertIsNone(p.allocation_slot([False]*5,-1))
        self.assertIsNone(p.allocation_slot([True,False,False,False,False],1))
        self.assertEqual(p.allocation_slot([True,False,False,False,False],2),1)
    def test_random_gate(self):
        self.assertEqual(sum(p.random_gate(f,r) for f in range(4) for r in range(256)),32)
    def test_target9_mathbox(self):
        # $8C14: 128*128 => high 64; *32 => 2048; +512+512.
        # Lateral is high byte 12 multiplied by 64, then signed by last byte.
        self.assertEqual(p.target9(128,128,64,0,512,((-16384,0),(0,-16384))),(-3072,-768))
        self.assertEqual(p.target9(128,128,64,128,512,((-16384,0),(0,-16384))),(-3072,768))
    def test_pursuit_and_hold(self):
        a=p.state_step(9,-4000,3000,-1500,0,-512,0,True)
        self.assertEqual(a[1:5],p.pursuit(-4000,3000,-1500,0,-512,0))
        self.assertTrue(p.state_step(4,-3000,0,0,0,-512,24,False)[5])
        self.assertEqual(p.state_step(4,-3000,0,0,0,-512,24,True)[1:3],(-2488,-24))
        self.assertTrue(p.target_reached(512,-512,0,0))
        self.assertFalse(p.target_reached(513,0,0,0))
    def test_retreat(self):
        self.assertEqual(p.retreat(-1024,1024),(-1152,1152))
        self.assertIsNone(p.retreat(16384,0))
        self.assertFalse(p.state_step(11,30720,0,0,0,0,0,False)[6])
    def test_transform_and_division(self):
        rows=((0,-16384,0),(16384,0,0),(0,0,16384))
        self.assertEqual(o.transform60((100,200,300),rows,(2,3,4)),(-198,103,304))
        self.assertEqual(o.transform50((100,200,300),rows,(2,3,4)),(202,-97,304))
        self.assertEqual(o.divide(750,1500),8192)
        self.assertEqual(o.divide(750,750),16384)
    def test_walker_original_primitives(self):
        self.assertEqual((o.AT_END-o.AT_BASE)//o.AT_SIZE,3)
        self.assertEqual(o.at_walk_tick(32726),-32759)
        self.assertEqual(o.at_pose_counter(255),0)
        self.assertEqual(o.aim_distance(0,0,0,0),0)
        self.assertEqual(o.aim_distance(100,100,0,0),102)
    def test_live_pursuit(self):
        f=hoth.Flight();states=set()
        for _ in range(600):
            f.advance(1/60,0,-104)
            for a in f.probe_field.objects:
                states.add(a.rom_state)
                self.assertIsNotNone(a.entry)
        self.assertTrue({2,9}<=states)

if __name__=='__main__':unittest.main()
