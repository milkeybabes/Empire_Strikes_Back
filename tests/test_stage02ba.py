import unittest
from game import flight_camera as fc, hoth
from game.flight_motion import FlightMotion, PERIOD
from game.math3d import Camera
from game.flight_render import RenderState

class OriginalCameraTests(unittest.TestCase):
    def test_captured_camera_rows(self):
        self.assertEqual(fc.camera_rows((-16384,0,0,-16384),30),((-16384,0,0),(0,-16375,-548),(0,-548,16375)))
        self.assertEqual(fc.camera_rows((-16334,-1279,1279,-16334),30,0,4,0),((-16328,-1351,-45),(1352,-16319,-546),(0,-548,16375)))
    def test_bank_lookup_and_mirror(self):
        for n in (0,1,30,63,64,65,560,1024):
            a,b=fc.host_bank_frame(n),fc.host_bank_frame(-n)
            self.assertEqual(a.r[1],b.r[1]);self.assertLessEqual(abs(a.r[2]+b.r[2]),1/16384)
    def test_live_and_interpolated_camera_same_kernel(self):
        f=hoth.Flight();f.practice_walkers();f.advance(hoth.DT*3,300,-104)
        r=RenderState(f,f.render_previous,1)
        self.assertEqual(r.cam.fr.r,f.ground.camera.fr.r)
        self.assertEqual(r.cam.fr.u,f.ground.camera.fr.u)
    def test_yaw_fine_residue_full_table(self):
        self.assertEqual(fc.FINE[78],(1424,-62))
        self.assertNotEqual(fc.camera_rows((-16384,0,0,-16384),0,0,77),fc.camera_rows((-16384,0,0,-16384),0))
