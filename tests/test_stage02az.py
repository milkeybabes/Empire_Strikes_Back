"""Stage 02AZ deployment and common nominal walker clock."""
import unittest,math
from game import hoth,walkers,enemy_scheduler as es
from game.flight_motion import MotionStep
from game.math3d import Camera

class DeploymentClockTests(unittest.TestCase):
    def test_first_allocations_consume_original_random_branches(self):
        field=walkers.WalkerField();field.start(origin=(368,14954))
        calls=[]
        def pair():calls.append('pair');return 0x92,0x34,0x12,0x34
        def byte():calls.append('byte');return 0x7f
        field.random_bytes=pair;field.random_byte=byte
        field.allocate('st');field.allocate('at')
        self.assertEqual(calls,['pair','pair','byte'])
        self.assertEqual(field.world_position(field.objects[0]),(-32400,19666))
        self.assertEqual(field.world_position(field.objects[1]),(-32400,508))

    def test_visible_at_saved_pair_does_not_read_extra_byte(self):
        from game.at_motion import View
        field=walkers.WalkerField();field.start()
        field.random_bytes=lambda:(128,0,0x12,0x34)
        field.random_byte=lambda:0
        field.allocate('at');w=field.objects.pop()
        w.at_view=View(16);field.record_vacancy(w)
        def forbidden():self.fail('extra random read on saved-pair branch')
        field.random_byte=forbidden
        field.allocate('at')
        self.assertEqual(field.world_position(field.objects[0]),(0x1234,-32768))

    def test_staggered_allocations_share_movement_tick_phase(self):
        field=walkers.WalkerField();field.start();field.next_spawn=float('inf')
        field.random_bytes=lambda:(0,0,0,0);field.random_byte=lambda:0
        field.allocate('st');field.update(.03,0,.03,Camera(),step=MotionStep(0,0))
        field.allocate('at');self.assertAlmostEqual(field.objects[1].at_clock,.03)
        field.update(.04,0,.07,Camera(),step=MotionStep(0,0))
        self.assertEqual([w.update_ticks for w in field.objects],[0,0])
        field.update(walkers.ST_TICK-.07,0,walkers.ST_TICK,Camera(),step=MotionStep(0,0))
        self.assertEqual([w.update_ticks for w in field.objects],[1,1])
        self.assertEqual((field.objects[0].st_counter,field.objects[1].at_counter),(1,1))

    def test_cannon_cooldown_follows_record_update_not_host_frame(self):
        f=hoth.Flight();f.enter_walkers();f.walker_field.next_spawn=float('inf')
        f.walker_field.allocate('at');w=f.walker_field.objects[0]
        f.projectile_random=lambda:0
        f.advance(hoth.DT,0,-104);self.assertEqual(w.cannon_cooldown,8)
        f.advance(hoth.DT,0,-104);self.assertEqual(w.cannon_cooldown,7)
        f.advance(hoth.DT,0,-104);self.assertEqual(w.cannon_cooldown,7)
        f.advance(hoth.DT,0,-104);self.assertEqual(w.cannon_cooldown,6)

    def test_host_coordinate_rotation_preserves_first_entry_words(self):
        field=walkers.WalkerField();field.start(origin=(-20000,30000),yaw=.81)
        field.random_bytes=lambda:(0x92,0x34,0x12,0x34);field.random_byte=lambda:0x23
        field.allocate('st');field.allocate('at')
        self.assertEqual(field.world_position(field.objects[0]),(12768,-30824))
        self.assertEqual(field.world_position(field.objects[1]),(12768,140))
        self.assertAlmostEqual(field.objects[0].heading+.81,math.pi)
