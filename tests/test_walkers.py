import unittest, math
from game import walkers,hoth,vg,laser
from game.math3d import Camera

class WalkerTests(unittest.TestCase):
    def test_original_model_counts(self):
        self.assertEqual([len(walkers.MODELS[k]) for k in (17,23,24)],[18,24,21])
        self.assertEqual([len(walkers.OPS[k]) for k in ('st','stleg','at','athead','atleg')],[23,39,31,27,20])
    def test_pose_and_topology(self):
        for kind,n in [('st',2),('at',4)]:
            for i in range(n):
                if kind=='at':self.assertEqual(len(walkers.leg_pose(kind,i,0)),12)
                self.assertNotEqual(walkers.leg_pose(kind,i,.35),walkers.leg_pose(kind,i,0))
            for pts,ops,b in walkers.geometry(kind,.7):
                self.assertTrue(all(0<=i<len(pts) and 0<=j<len(pts) for i,j,_ in ops))
    def test_handoff_and_motion(self):
        f=hoth.Flight(2,1234);f.damage.count=3;f.enter_walkers()
        self.assertEqual((f.wave,f.score,f.shields),(2,1234,3));self.assertFalse(f.walker_field.objects)
        f.advance(.25,0,-104)
        self.assertEqual([w.kind for w in f.walker_field.objects],['st','at']*3)
        old=f.walker_field.objects[0].depth;f.advance(1,0,-104)
        self.assertLess(f.walker_field.objects[0].depth,old);self.assertTrue(f.display().vecs)
    def test_shoot_st(self):
        f=hoth.Flight();f.enter_walkers();f.ground.camera=Camera()
        # The original kill gate is the front panel, not the full leg/body box.
        w=walkers.Walker('st',5000,0,math.pi);f.walker_field.objects=[w]
        pts=[]
        for i in (12,13,14,15):
            a,b,c=walkers.turn(walkers.MODELS[17][i],w.heading)
            pts.append(f.ground.camera.world_to_screen((w.depth+a,w.lateral+b,walkers.ST_BASE+c)))
        x,y=(sum(q[k] for q in pts)/4 for k in (0,1))
        b=laser.Bolt(-1,(0,-640),(round(x/(hoth.Q*hoth.SX)),round(y/(hoth.Q*hoth.SY))))
        f.on_fire(b);self.assertEqual((f.score,f.walker_field.destroyed,len(f.bursts)),(50,1,1));self.assertFalse(f.walker_field.objects)
    def test_at_requires_later_cable(self):
        field=walkers.WalkerField();field.objects=[walkers.Walker('at',15000,0,1.5)]
        self.assertIsNone(field.hit(Camera(),0,0));self.assertEqual(len(field.objects),1)
    def test_render_long_preview(self):
        f=hoth.Flight();f.enter_walkers()
        for j in range(20):
            f.advance(1,math.sin(j)*300,-104)
            self.assertTrue(all(math.isfinite(q) for v in f.display().vecs for q in v[:4]))
        self.assertTrue(f.walker_field.objects)

    def test_st_feet_contact_and_alternate(self):
        # Original foot trajectories replace the old fitted continuous curve.
        for slot in range(3):
            for phase in range(12):
                feet=[min(p[2] for p in walkers.st_leg_pose(i,phase*walkers.ST_TICK,slot)[12:]) for i in range(2)]
                self.assertEqual(min(feet)+walkers.ST_BASE,walkers.ST_GROUND+(15 if (phase+2*slot)%6==5 else 0))
    def test_st_original_slot_phases_and_cycle(self):
        for slot in range(3):
            for i in range(2):
                self.assertEqual(walkers.st_leg_pose(i,0,slot),walkers.st_leg_pose(i,walkers.ST_PERIOD,slot))
        self.assertNotEqual(walkers.st_leg_pose(0,0,0),walkers.st_leg_pose(0,0,1))
    def test_st_pose_uses_original_discrete_update(self):
        self.assertEqual(walkers.st_leg_pose(0,0),walkers.st_leg_pose(0,walkers.ST_TICK*.9))
        self.assertNotEqual(walkers.st_leg_pose(0,0),walkers.st_leg_pose(0,walkers.ST_TICK))

    def test_at_original_foot_lift_and_contact(self):
        for slot in range(3):
            for i in range(4):
                z=[walkers.at_leg_pose(i,j*walkers.AT_TICK,slot)[9][2] for j in range(80)]
                self.assertEqual(min(z),-4096)
                self.assertEqual(max(z),-4096+450)

    def test_at_original_joint_section_widths(self):
        for i in range(4):
            for j in range(80):
                p=walkers.at_leg_pose(i,j*walkers.AT_TICK)
                self.assertEqual(p[4][0]-p[3][0],512)
                self.assertEqual(p[5][1]-p[4][1],-256)
                self.assertEqual(p[10][0]-p[9][0],1024)
                self.assertEqual(p[11][1]-p[10][1],-512)

    def test_at_slot_pose_and_discrete_clock(self):
        self.assertNotEqual(walkers.at_leg_pose(0,0,0),walkers.at_leg_pose(0,0,1))
        for i in range(4):
            self.assertEqual(walkers.at_leg_pose(i,0),walkers.at_leg_pose(i,walkers.AT_TICK*.99))
            self.assertNotEqual(walkers.at_leg_pose(i,0),walkers.at_leg_pose(i,walkers.AT_TICK))

    def test_at_original_cycle(self):
        for slot in range(3):
            for i in range(4):
                for j in range(80):
                    self.assertEqual(walkers.at_leg_pose(i,j*walkers.AT_TICK,slot),walkers.at_leg_pose(i,walkers.AT_PERIOD+j*walkers.AT_TICK,slot))

    def test_at_formation_faces_and_advances_towards_camera(self):
        field=walkers.WalkerField();field.start()
        for _ in range(3):field.allocate('at')
        at=[w for w in field.objects if w.kind=='at']
        self.assertEqual(len(at),3)
        for w in at:
            self.assertLess(math.cos(w.heading),-.98)
            old=(w.depth,w.lateral);dt=.1
            w.update(dt,0)
            # Add back camera translation to isolate actual ground motion.
            advance=(w.depth-old[0]+2200*dt,w.lateral-old[1])
            self.assertLess(advance[0],0)
            self.assertAlmostEqual(advance[0],-51)
            self.assertAlmostEqual(advance[1],0)
            self.assertEqual(w.at_pose(),1)

    def test_initial_deployment_uses_inactive_record_entry(self):
        field=walkers.WalkerField();field.start(origin=(128,0))
        field.random_bytes=lambda:(0x92,0x34,0x12,0x34)
        field.random_byte=lambda:0x23
        for _ in range(3):field.allocate('st');field.allocate('at')
        st=[w for w in field.objects if w.kind=='st'];at=[w for w in field.objects if w.kind=='at']
        self.assertEqual([field.world_relative(w) for w in st],[(-32768,0x1268)]*3)
        self.assertEqual([field.world_position(w) for w in at],[(-32640,0x008c),(-32640,-8052),(-32640,0x108c)])
        self.assertTrue(all(w.heading==math.pi for w in field.objects))
        self.assertEqual([w.st_steering.phase for w in st],[0x40,0,0x60])
