import unittest
from game import falcon, hideout, audio, vector_capture
from game.falcon_combat import fighter_hit
from game.falcon_patrol import DATA, Fighter, relative
from game.falcon_effects import Shot, IDENTITY, launch_gate
from game.hoth_original import project86
from tests.test_falcon import depart


def start(events=None):
    f=depart(events=events)
    f.advance(hideout.DURATION+falcon.BLANK,0,-104)
    e=f.falcon.entry
    e.read=lambda:0
    e.view.base=e.view.rows=IDENTITY
    e.view.residue=[0,0,0]
    return f


def place(f,x=8192):
    e=f.falcon.entry
    e.view.base=e.view.rows=IDENTITY
    e.view.residue=[0,0,0]
    for i,s in enumerate(e.fighters):
        s.pos=(x if not i else -24000,0,0)
    f.x,f.y=0,-104
    f.falcon.pending=True


class TestBattle(unittest.TestCase):
    def test_fighter_envelope(self):
        p=(4096,0,0)
        self.assertEqual(fighter_hit(p,(20,10)),(True,True))
        self.assertEqual(fighter_hit(p,(20,11)),(False,True))
        self.assertEqual(fighter_hit(p,(21,0)),(False,True))
        self.assertEqual(fighter_hit(p,(61,0)),(False,False))

    def test_replacement_and_cancel(self):
        sounds=[]
        f=start(sounds)
        s=f.falcon
        place(f)
        old=s.entry.fighters[0]
        s.step(f,False)
        self.assertEqual((s.kills,s.remaining,f.score),(1,5,12445))
        self.assertIsNot(s.entry.fighters[0],old)
        self.assertEqual(s.lock,1)
        self.assertEqual(s.entry.fighters[0].pos,(31744,0,8192))
        self.assertIn(0x3c,sounds)
        self.assertEqual(s.cancel,4)
        self.assertEqual(sum(bool(p) for p in s.debris.slots),3)
        s.step(f,False)
        self.assertIsNone(s.target)
        self.assertIsNone(s.entry.previous[0])
        self.assertTrue(list(s.debris.draw(1,0)))
        for _ in range(25):s.step(f,False)
        self.assertFalse(any(s.debris.slots))

    def test_quota_scoring(self):
        sounds=[]
        f=start(sounds)
        f.jedi.mask=3
        s=f.falcon
        for _ in range(7):
            place(f)
            s.step(f,False)
        self.assertEqual((s.kills,s.remaining,f.targets[2]),(7,0,7))
        self.assertEqual((f.jedi.mask,f.jedi.awards),(7,1))
        self.assertEqual(f.score,12345+600+5000+1000)
        self.assertEqual(sounds.count(0x14),1)
        self.assertTrue(list(falcon.objective(0,0,0)))

    def test_jedi_set(self):
        f=start()
        f.jedi.mask=7
        f.falcon.remaining=1
        place(f)
        f.falcon.step(f,False)
        self.assertTrue(f.jedi.protected)
        self.assertEqual(f.score,12345+100+5000+20000)

    def test_slot_limits(self):
        self.assertEqual(launch_gate(2,0,129,{}),(15,0))
        self.assertEqual(launch_gate(2,48,128,{}),(15,None))
        self.assertEqual(launch_gate(2,48,129,{}),(15,1))
        self.assertEqual(launch_gate(2,48,255,{1}),(15,0))
        self.assertEqual(launch_gate(31,48,255,set(range(6))),(3,None))

    def test_spread_and_lifetime(self):
        s=Shot(0,(8192,0,0),(8,-8))
        s.advance(IDENTITY)
        self.assertEqual(s.pos,(7168,6,-6))
        for _ in range(63):self.assertTrue(s.advance(IDENTITY))
        self.assertEqual((s.state,s.ticks),('expired',8))
        for _ in range(7):self.assertTrue(s.advance(IDENTITY))
        self.assertFalse(s.advance(IDENTITY))

    def test_nearest_hit(self):
        for distance,winner in ((4096,'shot'),(8192,'tie'),(12000,'tie')):
            f=start()
            place(f)
            s=f.falcon
            s.shots[0]=Shot(0,(distance,0,0))
            s.step(f,False)
            self.assertEqual(s.kills,int(winner=='tie'))
            self.assertEqual(s.intercepts,int(winner=='shot'))
            self.assertEqual(s.kills+s.intercepts,1)

    def test_last_chance_intercept(self):
        events=[]
        f=start(events)
        place(f)
        s=f.falcon
        s.shots[0]=Shot(0,(700,0,0))
        s.step(f,False)
        self.assertEqual((f.score,s.intercepts,s.kills,f.impacts),(12348,1,0,0))
        self.assertEqual(s.shots[0].state,'burst')
        self.assertIn(audio.PROJECTILE_HIT,events)
        self.assertEqual(len(list(s.shot_display[0].draw(0,1))),30)

    def test_impact_latch_and_death(self):
        events=[]
        f=start(events)
        s=f.falcon
        f.damage.count=1
        for i in range(2):s.shots[i]=Shot(i,(700,0,0))
        s.step(f,False)
        self.assertEqual((s.kick,f.impacts,f.shields),(31,1,0))
        self.assertFalse(f.game_over)
        self.assertIn(0x21,events)
        for _ in range(29):s.step(f,False)
        self.assertFalse(s.shots)
        s.entry.view.rows=IDENTITY
        s.shots[0]=Shot(0,(700,0,0))
        f.advance(falcon.PERIOD,0,-104)
        self.assertTrue(f.game_over)
        trace=vector_capture.FrameTrace()
        f.display(True,trace)
        self.assertEqual(trace.groups[-1]['layer'],'game_over')
        n=s.entry.tick
        f.advance(2,0,-104,True)
        self.assertEqual(s.entry.tick,n)
        self.assertEqual(events[-1],0x1b)

    def test_shield_fade_and_warning(self):
        from game.hoth import A
        f=start()
        s=f.falcon
        s.damage_timer=30
        bars=list(falcon.shield_segments(s,0,A['hud_static']))
        self.assertEqual([v[5] for v in bars[:6]],[203]*6)
        s.damage_timer=0
        gone=list(falcon.shield_segments(s,0,A['hud_static']))
        self.assertTrue(gone)
        self.assertTrue(all(v[4]==4 for v in gone))
        s.hide_shields=True
        self.assertFalse(list(falcon.shield_segments(s,0,A['hud_static'])))

    def test_jedi_intercept(self):
        f=start()
        f.jedi.stage=1
        s=f.falcon
        s.shots[0]=Shot(0,(700,0,0))
        s.step(f,False)
        self.assertEqual((f.impacts,f.score,s.intercepts),(0,12348,1))

    def test_flyby_once(self):
        events=[]
        f=start(events)
        s=f.falcon
        fighter=s.entry.fighters[0]
        for d in (180,160,110,100,105,120,150,170):
            fighter.distance=d
            s.proximity(f,0,fighter)
        self.assertEqual(events[-3:],[0x06,0x35,0x39])
        self.assertEqual(events.count(0x39),1)

    def test_all_script_paths(self):
        for group in DATA['groups']:
            for spec in group:
                fighter=Fighter(*spec)
                for n in range(150):
                    fighter.flags|=0x400 if n%7==0 else 0x800
                    fighter.advance((n*23)&255)
                    self.assertTrue(all(-32000<=x<=31999 for x in fighter.pos))

    def test_live_mouse_run(self):
        # Actual yoke slew, normal four shields, held trigger, live RNG.
        f=depart()
        f.advance(hideout.DURATION+falcon.BLANK,0,-104)
        s=f.falcon
        for _ in range(650):
            rows=s.entry.view.rows
            visible=[relative(a.pos,(0,0,0),rows) for a in s.entry.fighters if a]
            options=[p for p in visible if max(abs(p[1]),abs(p[2]))<p[0]]
            x,y=project86(min(options)) if options else (0,0)
            f.advance(falcon.PERIOD,x,y-104,True)
            if f.game_over or s.stage=='field_entry':break
        self.assertGreaterEqual(s.kills,6)
        self.assertGreater(s.intercepts,0)
        self.assertEqual(s.stage,'field_entry')
        self.assertEqual(f.score,12345+600+5000+1000*(s.kills-6)+3*s.intercepts)
