import math,unittest
from game import hoth,mission,vg,walkers
from game.math3d import Camera,NEAR

class ScannerCloseupTests(unittest.TestCase):
    def test_sweep_moves_and_stops(self):
        xs=[mission.scanner_state(t)[0] for t in range(25)]
        self.assertEqual(xs[0],-400);self.assertEqual(xs[-1],400)
        self.assertEqual(xs,sorted(xs));self.assertGreater(len(set(xs)),15)
        self.assertEqual(mission.scanner_state(mission.SCAN_DURATION)[0],400)
    def test_original_marker_shapes(self):
        self.assertEqual([len(list(mission.scanner_segments(0,j))) for j in range(4)],[3,1,17,17])
        v=list(mission.scanner_segments(400,3,4,True));self.assertTrue(all(x[4]==4 for x in v))
    def test_flight_hud_uses_moving_scan(self):
        f=hoth.Flight();f.practice_walkers()
        for t in (0,2,4):
            f.advance(t-f.elapsed,0,-104)
            age=f.t-f.phase_start;x,_,c=mission.scanner_state(age)
            v=(x*hoth.Q*hoth.SX,238*hoth.Q*hoth.SY,x*hoth.Q*hoth.SX,313*hoth.Q*hoth.SY,vg.PALETTE[c],112/255)
            self.assertIn(v,f.display().vecs)
    def test_at_projection_and_st_unchanged(self):
        cam=Camera();a=walkers.Walker('at',10000,0,math.pi);s=walkers.Walker('st',10000,0,1.35)
        self.assertIs(s.view_camera(cam),cam)
        c=a.view_camera(cam);p=(1000,200,200);x,y=c.proj(p)
        self.assertAlmostEqual(x,y-vg.VGOFFY)
        self.assertAlmostEqual(cam.proj(p)[1]-vg.VGOFFY,1.5*(y-vg.VGOFFY))
    def test_cross_near_plane_inside_and_outside(self):
        c=Camera().with_projection(1,(-512,512,-576,576));d=vg.DisplayList()
        c.line_cam(d,(NEAR-.1,0,0),(NEAR+.1,0,.01),vg.GREEN)
        self.assertEqual(len(d.vecs),1)
        c.line_cam(d,(-100,0,0),(NEAR-1,0,0),vg.GREEN)
        self.assertEqual(len(d.vecs),1)
        c.line_cam(d,(-100,30,20),(1000,10,-20),vg.GREEN)
        self.assertEqual(len(d.vecs),2)
        self.assertTrue(all(-512-1e-8<=x<=512+1e-8 and -576-1e-8<=y<=576+1e-8 for v in d.vecs for x,y in (v[:2],v[2:4])))
    def test_practice_keeps_rear_legs_until_pass(self):
        f=hoth.Flight();f.practice_walkers();f.advance(5.4,0,-104)
        self.assertTrue(f.walker_field.objects);d=vg.DisplayList();f.walker_field.draw(d,f.ground.camera)
        self.assertTrue(d.vecs);self.assertTrue(all(math.isfinite(n) for v in d.vecs for n in v[:4]))
        self.assertLess(f.walker_field.objects[0].depth,0)
        f.advance(1.6,0,-104);self.assertEqual(f.trick_count,1);self.assertFalse(f.walker_field.objects)
    def test_actual_vertices_cull_not_centre(self):
        cam=Camera();w=walkers.Walker('at',-1000,0,math.pi)
        self.assertFalse(w.passed_camera(cam))
        w.depth=-3500;self.assertTrue(w.passed_camera(cam))
