import unittest,itertools
from game.enemy_scheduler import scan,ticks
from game import hoth,walkers,probe_motion as pm

class SchedulerTests(unittest.TestCase):
    def test_all_signed_quotas_and_occupancies(self):
        # Reference expressed as the maximum scan index, not the runtime loop.
        for size,walker in ((5,False),(3,True)):
            for active in itertools.product((False,True),repeat=size):
                for quota in range(-128,128):
                    expected=None if quota<=0 else next((i for i in range(min(size,quota)) if not active[i]),None)
                    self.assertEqual(scan(active,quota,walker=walker),expected)
    def test_boundary(self):
        self.assertIsNone(scan([False]*5,0))
        self.assertIsNone(scan([True,False],0))
        self.assertIsNone(scan([False]*3,0,walker=True))
    def test_walker_ticks_and_replacement(self):
        f=walkers.WalkerField();f.start()
        for n in range(1,4):
            f.update(pm.ENTRY_PERIOD,0,n*pm.ENTRY_PERIOD)
            self.assertEqual([(w.kind,w.slot) for w in f.objects],[(k,i) for i in range(n) for k in ('st','at')])
        f.objects=[w for w in f.objects if w.slot!=1]
        f.update(pm.ENTRY_PERIOD,0,4*pm.ENTRY_PERIOD)
        self.assertEqual([(w.kind,w.slot) for w in f.objects[-2:]],[('st',1),('at',1)])
        f.quota={'st':-1,'at':0};f.objects.clear()
        f.update(pm.ENTRY_PERIOD,0,5*pm.ENTRY_PERIOD)
        self.assertFalse(f.objects)
    def test_probe_allocation_clock(self):
        f=hoth.Flight();p=f.probe_field;p.next_spawn=0
        for n in range(1,6):
            p.update(pm.ENTRY_PERIOD,0,n*pm.ENTRY_PERIOD,f.ground.rng,f.ground.clock)
            self.assertEqual([q.slot for q in p.objects],list(range(n)))
        p.objects.pop(2)
        p.update(pm.ENTRY_PERIOD,0,6*pm.ENTRY_PERIOD,f.ground.rng,f.ground.clock)
        self.assertEqual(p.objects[-1].slot,2)
        p.quota=-1;p.objects.clear()
        p.update(pm.ENTRY_PERIOD,0,7*pm.ENTRY_PERIOD,f.ground.rng,f.ground.clock)
        self.assertFalse(p.objects)
    def test_clock_partition(self):
        a=0.;n=0
        for _ in range(60):
            m,a=ticks(a,1/60,pm.ENTRY_PERIOD);n+=m
        m,b=ticks(0,1,pm.ENTRY_PERIOD)
        self.assertEqual(n,m);self.assertAlmostEqual(a,b)

    def test_rom_relocation_branches(self):
        from game.enemy_scheduler import st_entry,at_entry
        # Bank 1: visibility bit CLEAR resets both coordinates; SET retains them.
        self.assertEqual(st_entry(0x4000,0x4000,0x92,0x34),(-32768,0x1268))
        self.assertEqual(st_entry(0x4000,0x4000,0x92,0x34,True),(-16384,0x1268))
        self.assertEqual(st_entry(123,456,0x12,0x81),(-11774,-32768))
        self.assertEqual(st_entry(123,456,0x12,0x81,True),(-11774,-32312))
        # Bank 0: visible and random A negative takes the saved-pair branch.
        self.assertEqual(at_entry(0x4000,-8192,0x80,0,0x12,0x34,0,0,True),(0x1234,24576))
        # Invisible ignores A sign, resets to player X, then performs the MUL.
        self.assertEqual(at_entry(0,0x1200,0x80,0x40,0,0,0x23,0x1000),(-28672,0x508c))
        self.assertEqual(at_entry(0,0x1200,0,0x40,0,0,0x23,0x1000,True),(-32768,0x508c))
    def test_destroyed_walkers_relocate_using_prior_visibility(self):
        from game import st_view,at_motion
        field=walkers.WalkerField();field.start(origin=(1000,2000))
        field.random_bytes=lambda:(0x92,0x34,0x12,0x34)
        field.random_byte=lambda:0x23
        field.allocate('st');field.allocate('at')
        a,b=field.objects
        a.depth=2000;a.lateral=1000;a.st_view=st_view.View(0x10,0,(0,0,0))
        b.depth=2000;b.lateral=1000;b.at_view=at_motion.View(0x10)
        for w in (a,b):field.record_vacancy(w);field.objects.remove(w)
        field.allocate('st');field.allocate('at')
        st,at=field.objects
        # Prior absolute world position = (-1000,1000); ST flips X and
        # replaces Y; AT takes the visible old-pair branch and flips Y.
        self.assertEqual(field.world_position(st),(31768,0x1268))
        self.assertEqual(field.world_position(at),(0x1234,-31768))
        self.assertEqual(field.births,{'st':[2,0,0],'at':[2,0,0]})
    def test_passed_walkers_keep_slot(self):
        f=walkers.WalkerField();f.start();f.allocate('st');w=f.objects[0]
        w.depth=-1000;w.lateral=0
        f.update(.1,0,.1)
        self.assertIn(w,f.objects);self.assertEqual(f.births['st'][0],1)
    def test_generator_closes_allocation(self):
        f=hoth.Flight();f.enter_walkers();f.generator.position=400
        f.advance(.2,0,-104)
        self.assertEqual(f.walker_field.quota,{'st':-1,'at':-1})
        self.assertFalse(f.walker_field.objects)
