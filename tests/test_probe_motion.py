import unittest
from game import probe_motion as pm, hoth, vg

class ProbeMotionTests(unittest.TestCase):
    def test_pool(self):
        self.assertEqual((pm.RECORD_BASE,pm.RECORD_END,pm.RECORD_SIZE,pm.SLOTS),(0x49d2,0x4a54,26,5))
        self.assertEqual([pm.initial_record(i)[11] for i in range(5)],[0x33,0x10,0x27,0x5a,0x45])
    def test_boundary(self):
        # Exact instruction arithmetic, with two captured raw birth positions
        # as output examples; input bytes here are compatible synthetic inputs.
        self.assertEqual(pm.boundary(0xaf,0x1c),(12088,-32768))
        self.assertEqual(pm.boundary(0xa8,0xd6),(-5972,-32768))
        self.assertEqual(pm.boundary(0x12,0x34),(-32768,0x1268))
        for a in range(256):
            for b in (0,127,128,255):
                x,y=pm.boundary(a,b)
                self.assertEqual(y if a&128 else x,-32768)
                self.assertTrue(-16384<=(x if a&128 else y)<=16383)
    def test_incoming_known_updates(self):
        self.assertEqual(pm.incoming(-30374,13655,-512,-24),(-28154,12817))
        self.assertEqual(pm.incoming(-28154,12817,-512,-24),(-26094,12030))
        self.assertEqual(pm.incoming(12088,-32768,-512,-24),(11661,-30705))
    def test_pursuit_kernel_bounds(self):
        for t in (-32768,-20000,0,20000,32767):
            x,y,_,_=pm.pursuit(0,0,t,t,0,0)
            self.assertLessEqual(abs(x),1024);self.assertLessEqual(abs(y),1024)
    def test_rear_entry_visible(self):
        f=hoth.Flight();rear=set();visible=set()
        for _ in range(600):
            f.advance(1/60,0,-104)
            if f.phase!='probes':break
            self.assertLessEqual(len(f.probe_field.objects),pm.SLOTS)
            self.assertEqual(len({p.slot for p in f.probe_field.objects}),len(f.probe_field.objects))
            for p in f.probe_field.objects:
                if p.was_behind:rear.add(p)
                if p in rear and p.depth>850:
                    dl=vg.DisplayList();p.draw(dl,f.ground.camera)
                    if dl.vecs:visible.add(p)
        self.assertTrue(visible)
