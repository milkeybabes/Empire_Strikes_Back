import math,unittest
from game import hoth,jedi,walkers,laser,vg
from game.math3d import Camera

class JediTests(unittest.TestCase):
    def test_targets_at_starting_waves(self):
        for w,n in ((1,6),(2,8),(3,10)):
            f=hoth.Flight(w);self.assertEqual(f.probots,n)
            f.enter_walkers();self.assertEqual(f.walkers_remaining,n)
    def test_sequential_letters_and_complete_award(self):
        j=jedi.Jedi()
        for phase,mask in ((1,1),(1,3),(0,7)):
            self.assertEqual(j.award(phase),5000);self.assertEqual(j.mask,mask)
        self.assertEqual(j.award(3),25000);self.assertEqual((j.mask,j.timer,j.completed),(15,0x01c000,1))
        self.assertTrue(j.protected)
    def test_phase_mode_and_bonus_without_protection(self):
        j=jedi.Jedi(0x10)
        self.assertEqual(j.award(1),5000);self.assertEqual(j.mask,2)
        self.assertEqual(j.award(1),5000);self.assertEqual(j.mask,2)
        j.award(0);j.award(3);self.assertEqual(j.award(2),25000)
        self.assertEqual(j.timer,0)
    def test_timer_original_decrement_table(self):
        for count,step in enumerate(jedi.TIMER_STEPS):
            j=jedi.Jedi(timer=jedi.TIMER_START,completed=count)
            j.timer_tick();self.assertEqual(j.timer,jedi.TIMER_START-step)
        j=jedi.Jedi(timer=jedi.TIMER_START,completed=1)
        for _ in range(255):j.timer_tick()
        self.assertEqual(j.timer,448);j.timer_tick();self.assertEqual(j.timer,0)
    def test_protection_and_end_flicker(self):
        f=hoth.Flight();f.jedi.timer=0x10000;f.take_hit()
        self.assertEqual((f.shields,f.impacts),(4,0))
        f.jedi.timer=0x5800;f.take_hit();self.assertEqual((f.shields,f.impacts),(3,1))
        f.jedi.timer=0x5000;f.take_hit();self.assertEqual(f.shields,3)
        f.jedi.timer=0;f.take_hit();self.assertEqual(f.shields,2)
    def test_complete_display_clears_letters_not_timer(self):
        j=jedi.Jedi()
        for i in range(4):j.award(i)
        for i in range(48):j.display_tick()
        self.assertEqual(j.mask,15);j.display_tick()
        self.assertEqual(j.mask,0);self.assertTrue(j.protected)
        self.assertTrue(list(j.segments()))
    def test_original_shapes_and_render_purity(self):
        self.assertEqual([len(list(jedi.glyph_edges(i))) for i in range(4)],[4,5,6,3])
        f=hoth.Flight();f.jedi.award(0)
        old=f.jedi.__dict__.copy();v=f.display().vecs
        self.assertEqual(old,f.jedi.__dict__)
        self.assertTrue(all(math.isfinite(x) for s in v for x in s[:4]))
    def test_handoff_and_multiplier(self):
        f=hoth.Flight();f.award_letter(0);f.enter_walkers()
        self.assertEqual((f.jedi_letters,f.score),(1,5000))
        w=walkers.Walker('st',15000,0,0)
        for _ in range(6):f.walker_killed(w)
        self.assertEqual((f.walkers_remaining,f.jedi_letters,f.score),(0,2,10300))
        f.walker_killed(w);self.assertEqual(f.score,10800)
        self.assertEqual(f.targets[:2],[7,7])
        f.enter_hideout();self.assertEqual(f.jedi_letters,2)
    def test_diagnostic_actual_eye_kill(self):
        f=hoth.Flight();f.practice_jedi();f.ground.camera=Camera()
        w=f.walker_field.objects[0];poly=w.eye_polygon(f.ground.camera)
        x=sum(p[0] for p in poly)/4;y=sum(p[1] for p in poly)/4
        f.on_fire(laser.Bolt(-1,(0,-640),(round(x/(hoth.Q*hoth.SX)),round(y/(hoth.Q*hoth.SY)))))
        self.assertEqual((f.score,f.jedi.mask,f.walkers_remaining),(25075,15,0))
        self.assertTrue(f.jedi.protected);self.assertTrue(f.bursts)
    def test_trick_boundaries_rearm_and_cap(self):
        w=object();other=object();p=walkers.trick_proximity
        self.assertEqual(p(None,[(w,2000,0)]),(None,False))
        self.assertEqual(p(None,[(w,-2000,999)]),(w,True))
        self.assertEqual(p(w,[(w,2999,1499),(other,0,0)]),(w,False))
        self.assertEqual(p(w,[(w,3000,0)]),(None,False))
        self.assertEqual(p(None,[(w,0,0)]),(w,True))
        self.assertEqual(jedi.trick_value(895000),900000)
        self.assertEqual(jedi.trick_value(900000),900000)
    def test_trick_award_is_not_letter(self):
        f=hoth.Flight();f.practice_walkers();f.advance(8,0,-104)
        self.assertEqual((f.score,f.jedi_letters,f.trick_count),(5000,0,1))
