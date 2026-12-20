import unittest
from game import probe_motion as pm, probot, hardware_rng as hw
from game.flight_camera import camera_rows
from game.hoth_original import transform60

class ProbeStateCorrections(unittest.TestCase):
    def test_state10_signed_axis_independent_offset(self):
        for a in (0,128):
            for b in (0,128):
                for c in range(256):
                    v=1024 if a==0 else -1024; off=8*c-1024
                    expected=(pm.s16(30000+v),pm.s16(-32000+off)) if b==0 else (pm.s16(30000+off),pm.s16(-32000+v))
                    self.assertEqual(pm.target10(30000,-32000,a,b,c,0),expected)
    def test_state10_angle_sign(self):
        self.assertEqual(pm.state_step(10,1024,0,0,0,0,0,True,1)[1:3],(1024,-128))
        self.assertEqual(pm.state_step(10,1024,0,0,0,0,0,True,-1)[1:3],(1024,128))
    def test_pursuit_full_matrix(self):
        m=camera_rows((-16384,0,0,-16384),400,0,7)
        depth=(((180*190)>>8)*32+512+768);side=-((depth>>8)*33)
        self.assertEqual(pm.target9(180,190,33,128,768,m),transform60((depth,side,0),m)[:2])
    def test_zero_state_no_close_retreat(self):
        p=probot.Probot(0,0);p.begin_entry(0,(0,0),0);p.rom_state=0
        p.advance_entry(pm.ENTRY_PERIOD,0,0,0,lambda:(1,0,0,0))
        self.assertEqual((p.rom_state,p.rom_z),(0,512))
    def test_allocation_precedes_update(self):
        p=probot.ProbeField();p.next_spawn=0;r=hw.HardwareRNG();r.write_reset(128,0)
        p.update(pm.ENTRY_PERIOD,0,pm.ENTRY_PERIOD,r,0)
        self.assertEqual(len(p.objects),1);self.assertEqual(p.objects[0].rom_ticks,1)
