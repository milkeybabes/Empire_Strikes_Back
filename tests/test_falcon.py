import unittest
from game import hoth, hideout, falcon, audio_cues, escape_camera, vector_capture
from game.laser import FIELD
from game import falcon_patrol as fp


def depart(wave=1,events=None):
    f=hoth.Flight(wave,12345,sound=events.append if events is not None else None)
    f.enter_walkers()
    f.enter_hideout()
    return f


class TestEscape(unittest.TestCase):
    def test_hideout_then_three_fields(self):
        f=depart()
        f.advance(hideout.DURATION-FIELD,0,-104)
        self.assertEqual(f.phase,'hideout')
        for _ in range(3):
            f.advance(FIELD,0,-104)
            self.assertEqual(f.phase,'escape')
            self.assertEqual(len(f.display(True).vecs),4)
        f.advance(FIELD,0,-104)
        self.assertEqual(f.phase,'falcon')
        self.assertEqual(f.falcon.entry.tick,1)

    def test_session_and_audio(self):
        e=[]
        f=depart(3,e)
        f.damage.count=2
        f.jedi.mask=3
        f.targets[2]=11
        f.advance(2.1,20,-50)
        self.assertEqual((f.wave,f.score,f.shields,f.jedi.mask),(3,12345,2,3))
        self.assertEqual(f.falcon.remaining,11)
        self.assertEqual(e,[0x23,0x45,0x24,0x2c])
        f.advance(3,20,-50)
        self.assertEqual(e[:4],[0x23,0x45,0x24,0x2c])
        self.assertNotIn(0x24,e[4:])
        self.assertNotIn(0x2c,e[4:])
        self.assertEqual(f.jedi.stage,2)

    def test_music_gate(self):
        self.assertEqual(audio_cues.falcon_intro(0x7fff),(0x24,0x2c))
        self.assertEqual(audio_cues.falcon_intro(0x8000),(0x24,))

    def test_beam_and_cleanup(self):
        e=[]
        f=depart(events=e)
        f.advance(.2,8,-40,True)
        self.assertIn(0x4d,e)
        f.advance(1.85,8,-40)
        self.assertFalse(f.trigger.bolts)
        self.assertIsNone(f.falcon.target)
        f.advance(.001,8,-40,True,True)
        f.advance(.05,8,-40)
        self.assertEqual(e[-1],0x3f)
        self.assertIsNone(f.bolo)
        side=f.falcon.side
        self.assertIsNotNone(f.falcon.target)
        f.advance(.06,8,-40,True)
        self.assertEqual(f.falcon.side,-side)
        f.advance(.5,8,-40)
        self.assertIsNone(f.falcon.target)

    def test_chunking(self):
        a,b=depart(),depart()
        a.advance(4,0,-104)
        for _ in range(240):
            b.advance(1/60,0,-104)
        self.assertEqual(a.phase,b.phase)
        self.assertEqual(a.falcon.entry.tick,b.falcon.entry.tick)
        self.assertAlmostEqual(a.acc,b.acc)
        self.assertEqual(a.falcon.entry.visible,b.falcon.entry.visible)

    def test_first_target(self):
        def target(wave,tick):
            ship=fp.formation(wave)[0]
            for _ in range(tick):ship.advance(0)
            return ship.pos
        self.assertEqual(target(1,34),(23040,0,8192))
        self.assertEqual(target(1,38),(20992,0,8192))
        self.assertEqual(target(2,18),(27136,0,12800))
        self.assertEqual(target(3,20),(26624,0,8192))
        view=escape_camera.View()
        view.follow(target(1,1))
        self.assertEqual(view.residue,[18,0,8])
        self.assertEqual(view.rows[0],(-16374,-5,585))

    def test_trace_and_smooth_render(self):
        f=depart()
        f.advance(3,100,-20,True)
        trace=vector_capture.FrameTrace()
        d=f.display(True,trace)
        self.assertEqual(trace.end,len(d.vecs))
        self.assertEqual(d.vecs,f.display(True).vecs)
        self.assertIn('rows_q14',trace.payload['camera'])
        self.assertEqual(trace.groups[0]['layer'],'space_stars')
        self.assertGreater(trace.groups[0]['end'],0)
        self.assertEqual(trace.groups[-2]['end']-trace.groups[-2]['start'],46)

    def test_practice_and_defeat(self):
        f=depart()
        f.damage.dead=True
        f.advance(10,0,-104)
        self.assertEqual(f.phase,'hideout')
        self.assertIsNone(f.falcon)

    def test_camera_independent_of_yoke(self):
        a,b=depart(),depart()
        a.advance(8,400,200)
        b.advance(8,-400,-300)
        self.assertEqual(a.falcon.entry.view.rows,b.falcon.entry.view.rows)
        self.assertNotEqual(a.x,b.x)
        self.assertNotEqual(a.cy,b.cy)
        self.assertEqual((a.cx,b.cx),(0,0))

        self.assertEqual(a.falcon.entry.visible,b.falcon.entry.visible)

    def test_continued_tracking(self):
        f=depart()
        f.advance(hideout.DURATION+falcon.BLANK,0,-104)
        e=f.falcon.entry
        e.read=lambda:0  # No accepted shots in this camera-only comparison.
        for n in range(1,77):
            if n>1:f.advance(falcon.PERIOD,0,-104)
            self.assertEqual(n,e.tick)
            if n>38:
                self.assertNotEqual(e.render_rows,e.view.rows)
                self.assertGreater(len(e.visible),25)
                self.assertTrue(any(p!=e.old.get(i,p) for i,p in e.visible.items()))
            if n in (38,39,70):
                self.assertEqual(sum(len(list(fp.segments(p))) for p in e.poses),
                                 {38:0,39:94,70:282}[n])
        self.assertEqual(e.view.rows[0],(10898,-9820,7295))
        self.assertEqual(e.fighters[0].pos,(3433,0,8732))

    def test_battle_and_retreat(self):
        for wave in (1,2,3):
            f=depart(wave)
            f.advance(hideout.DURATION+falcon.BLANK,0,-104)
            e=f.falcon.entry
            e.read=lambda:0
            f.advance(438*falcon.PERIOD,0,-104)
            self.assertEqual(f.falcon.stage,'battle')
            f.advance(falcon.PERIOD,0,-104)
            self.assertEqual((e.tick,f.falcon.stage),(440,'retreat'))
            last=e.view.rows
            old=e.visible
            f.advance(falcon.PERIOD,0,-104)
            self.assertEqual(e.render_rows,last)
            self.assertEqual(e.old,old)
            self.assertNotEqual(e.view.rows,last)
            f.advance(12,0,-104)
            self.assertEqual(f.falcon.stage,'asteroids')
            self.assertFalse(any(e.fighters))
            self.assertIsNone(f.falcon.destroyer)
            self.assertGreater(f.falcon.asteroids.tick,0)
            self.assertFalse(f.falcon.shots)

    def test_render_does_not_move_fighters(self):
        f=depart()
        f.advance(5.4,0,-104)
        e=f.falcon.entry
        trace=vector_capture.FrameTrace()
        frame=f.display(True,trace)
        self.assertEqual(frame.vecs,f.display(True).vecs)
        group=next(g for g in trace.groups if g['layer']=='tie_formation')
        self.assertEqual(group['end']-group['start'],94*sum(p is not None for p in e.poses))
        self.assertGreater(group['end'],group['start'])
