"""Regression fixtures for the decoded AT-ST local geometry."""
import unittest
from game import st_articulation as st, walkers, vg
from game.math3d import Camera

class STArticulationTests(unittest.TestCase):
    def test_original_slot_table(self):
        self.assertEqual(st.DATA['slots'],[[[44,40,80],[48,40,-80]],[[52,40,80],[56,40,-80]],[[60,40,80],[64,40,-80]]])
    def test_keyframe_signed_rounding(self):
        self.assertEqual(st.interpolate(0x2d,0),(-210,0,-87))
        self.assertEqual(st.interpolate(0x2d,1),(-218,0,-44))
        self.assertEqual(st.interpolate(0x2d,2),(-225,0,0))
    def test_vertex_fixture(self):
        self.assertEqual(st.leg_vertices(0,0,0),[(40,130,-100),(40,130,0),(40,30,0),(40,30,-100),(-133,117,-174),(-208,117,-99),(-208,42,-99),(-133,42,-174),(-7,105,-761),(-57,105,-811),(-57,55,-811),(-7,55,-761),(225,98,-974),(175,104,-1024),(175,54,-1024),(225,60,-974),(353,97,-1024),(353,60,-1024)])
    def test_all_slot_phase_offsets(self):
        for slot in range(3):
            for phase in range(12):
                for leg in range(2):
                    self.assertEqual(st.leg_vertices(slot,leg,phase),st.leg_vertices(0,leg,(phase+2*slot)%12))
    def test_all_live_geometries(self):
        for slot in range(3):
            for phase in range(12):
                g=list(walkers.geometry('st',phase*walkers.ST_TICK,st_slot=slot))
                for leg in range(2):
                    self.assertEqual(g[leg][0],st.leg_vertices(slot,leg,phase))
                w=walkers.Walker('st',5000,0,1.35,age=phase*walkers.ST_TICK);w.slot=slot
                dl=vg.DisplayList();w.draw(dl,Camera());self.assertTrue(dl.vecs)
