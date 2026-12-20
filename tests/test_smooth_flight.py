import math
import unittest
from game import hoth
from game.flight_motion import FlightMotion, PERIOD
from game.flight_render import RenderState

class SmoothFlightTests(unittest.TestCase):
    def test_turn_no_whole_angle_jumps(self):
        m=FlightMotion()
        deltas=[m.advance(1/60,112,0).turn for _ in range(240)]
        self.assertTrue(all(a>=-1e-10 for a in deltas))
        self.assertLess(max(deltas),math.radians(1))
        # At full input the large/small quantized commands no longer produce
        # stationary frames alternating with complete five-degree jumps.
        self.assertGreater(min(deltas[30:]),0.)
        self.assertLess(max(abs(a-b) for a,b in zip(deltas,deltas[1:])),math.radians(.2))

    def test_constant_deflection_does_not_pulse(self):
        # Stage 02U user trace exposed 14–34 deg/s oscillation even
        # with a stationary mouse. Test several constant deflections.
        for x in (112,-112,80,-80,45,-45,10):
            with self.subTest(x=x):
                m=FlightMotion()
                rates=[math.degrees(m.advance(1/60,x,0).turn)*60 for _ in range(720)][240:]
                self.assertLess(max(rates)-min(rates),.12)
                self.assertTrue(all(r*x>0 for r in rates))

    def test_residue_adapter_keeps_original_matrix(self):
        from game.flight_motion import turn_update, rotate_matrix, ONE
        m=FlightMotion();r=0;matrix=(-ONE,0,0,-ONE)
        for x in [112]*30+[-80]*30+[45]*20+[0]*10:
            r,s,c=turn_update(r,x)
            if s:matrix=rotate_matrix(matrix,s,c)
            m.advance(PERIOD,x,0)
            self.assertEqual((m.residue,m.matrix),(r,matrix))

    def test_turn_conserves_heading_after_release(self):
        m=FlightMotion()
        for _ in range(600):m.advance(1/60,112,0)
        for _ in range(180):m.advance(1/60,0,0)
        self.assertAlmostEqual(m.world_yaw,m.target_yaw,places=9)
        self.assertAlmostEqual(math.sin(m.world_yaw),math.sin(m.yaw),places=9)

    def test_bank_moves_between_native_updates(self):
        m=FlightMotion();banks=[]
        for _ in range(8):
            m.advance(PERIOD/8,112,0);banks.append(m.world_bank)
        self.assertEqual(banks,[2.,4.,6.,8.,10.,12.,14.,16.])

    def test_render_interpolates_without_mutating_simulation(self):
        f=hoth.Flight();f.practice_walkers();f.advance(hoth.DT*2.25,200,-104)
        w=f.walker_field.objects[0];old=f.render_previous.objects[w]
        a=RenderState(f,f.render_previous,0);b=RenderState(f,f.render_previous,.5);c=RenderState(f,f.render_previous,1)
        self.assertEqual(a.obj(w).depth,old.depth)
        self.assertAlmostEqual(b.obj(w).depth,(old.depth+w.depth)/2)
        self.assertEqual(c.obj(w).depth,w.depth)
        before=f.display().vecs
        for _ in range(4):f.display(smooth=True)
        self.assertEqual(f.display().vecs,before)
        self.assertEqual(len(b.points),len(f.ground.points))
        for previous,p,q in zip(f.ground.previous_points,f.ground.points,b.points):
            if previous is None:self.assertEqual(p,q)

    def test_sixty_hz_render_does_not_hold_world_pose(self):
        f=hoth.Flight();f.practice_walkers();poses=[]
        for i in range(120):
            f.advance(1/60,200 if i<60 else -200,-104)
            r=RenderState(f,f.render_previous,f.acc/hoth.DT)
            w=r.obj(f.walker_field.objects[0]);poses.append((w.depth,w.lateral,w.heading))
            self.assertTrue(all(math.isfinite(q) for v in f.display(smooth=True).vecs for q in v[:4]))
        self.assertTrue(all(a!=b for a,b in zip(poses[6:],poses[7:])))
