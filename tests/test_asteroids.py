"""ROM-free checks for entry, hazards, controls and the wave result."""
import json
import unittest
from game import asteroid_field as a, falcon, hoth, jedi, start_screen, vector_capture

P=falcon.PERIOD


def practice(wave=1,events=None,bonus=0):
    f=hoth.Flight(wave,sound=events.append if events is not None else None,start_bonus=bonus)
    falcon.practice(f)
    return f


def setup_target(f,depth=700,slot=0):
    ship=f.falcon
    field=ship.asteroids
    ship.entry.view.rows=ship.entry.view.base=a.UNIT
    rock=field.slots[slot]
    rock.mode=4
    rock.pos=a.add(field.origin,(2*depth,0,0))
    rock.velocity=(0,0,0)
    rock.flash=0
    return rock


class TestAsteroids(unittest.TestCase):
    def test_axes_in_rotating_view(self):
        self.assertEqual(a.velocity(a.UNIT,0,0),(256,0,0))
        self.assertEqual(a.velocity(a.UNIT,112<<8,-104<<8),(256,224,-208))
        self.assertEqual(a.velocity(a.UNIT,-112<<8,120<<8),(256,-224,240))
        roll=((16384,0,0),(0,0,-16384),(0,16384,0))
        self.assertEqual(a.velocity(roll,56<<8,20<<8),(256,-40,112))
        self.assertEqual(a.add((32767,-32768,0),(1,-1,-5)),(-32768,32767,-5))

    def test_player_steers_starfield_and_rock(self):
        left,right=practice(),practice()
        for f,x in ((left,-440),(right,440)):
            setup_target(f,9000)
            f.advance(8*P,x,-104)
        l,r=left.falcon,right.falcon
        self.assertEqual(l.entry.view.rows,r.entry.view.rows)
        self.assertNotEqual(l.entry.view.rows,a.UNIT)
        self.assertLess(l.asteroids.origin[1],0)
        self.assertGreater(r.asteroids.origin[1],0)
        self.assertGreater(l.asteroids.slots[0].pose[0][1],r.asteroids.slots[0].pose[0][1])
        self.assertNotEqual(l.entry.visible,r.entry.visible)

    def test_launch_limits(self):
        for wave,capacity,delay in ((1,3,9),(2,3,8),(5,4,7),(26,10,4),(99,10,2)):
            field=a.Field(wave,lambda:0)
            self.assertEqual((len(field.slots),field.capacity,field.interval),(10,capacity,delay))
        f=practice()
        field=f.falcon.asteroids
        self.assertEqual((field.tick,field.launches),(1,1))
        f.advance(8*P,0,-104)
        self.assertEqual(field.launches,1)
        f.advance(P,0,-104)
        self.assertEqual(field.launches,2)

    def test_squeeze_then_coast(self):
        for mode,v in ((5,(-640,-1024,-512)),(6,(-640,-512,-1024))):
            rock=a.Rock(0,-2,pos=(20480,16384,16384),mode=mode)
            rock.move((0,0,0))
            self.assertEqual((rock.velocity,rock.mode,rock.pitch),(v,mode,254))
            rock.pos=(20480,8192,8192)
            rock.move((0,0,0))
            self.assertEqual(rock.mode,4)
            pos,v=rock.pos,rock.velocity
            rock.move((256,1000,-1000))
            self.assertEqual(rock.pos,a.add(pos,v))

    def test_cull_edges(self):
        for pos,inside in (((512,0,0),False),((514,512,0),True),
                           ((514,514,0),False),((514,0,-514),False)):
            rock=a.Rock(0,1,pos=pos)
            self.assertEqual(rock.visible((0,0,0),a.UNIT) is not None,inside)
            self.assertEqual(rock.pos is not None,inside)

    def test_fire_sparks_without_destroying(self):
        f=practice()
        rock=setup_target(f,4000)
        pos=rock.pos
        f.advance(P,0,-104,True)
        field=f.falcon.asteroids
        self.assertEqual((rock.pos,rock.flash,f.score),(pos,0,0))
        self.assertEqual(len(list(field.reflections(f.falcon.target))),8)
        self.assertTrue(list(a.strokes(rock.pose)))

    def test_collision_priority_and_cooldown(self):
        events=[]
        f=practice(events=events)
        first=setup_target(f,768)
        setup_target(f,769,1)
        setup_target(f,600,2)
        f.advance(P,0,-104,True)
        field=f.falcon.asteroids
        self.assertEqual((field.impacts,f.impacts,f.shields),(2,1,3))
        self.assertEqual(len(field.flashes),2)
        self.assertEqual((first.flash,first.impact),(13,(0,-104)))
        self.assertIn(0x49,events)
        f.advance(P,0,-104)
        self.assertEqual((field.impacts,f.shields),(3,3))
        f.advance(6*P,0,-104)
        self.assertIsNone(first.pos)

    def test_last_hit_ends_flight(self):
        f=practice()
        f.damage.count=0
        setup_target(f)
        f.advance(P,0,-104)
        self.assertTrue(f.game_over)
        before=f.falcon.asteroids.tick
        f.advance(600*P,100,-104)
        self.assertEqual((f.falcon.asteroids.tick,f.score,f.jedi.mask),(before,0,0))

    def test_capture_and_render_are_read_only(self):
        f=practice()
        setup_target(f,5000)
        f.advance(1.5*P,130,-40)
        trace=vector_capture.FrameTrace()
        d=f.display(True,trace)
        self.assertEqual(f.display(True).vecs,d.vecs)
        payload=json.loads(json.dumps(trace.payload))
        self.assertEqual(payload['asteroids']['update'],2)
        self.assertIn('asteroid',[g['layer'] for g in payload['groups']])
        self.assertEqual(len(d.vecs),trace.end)

    def test_all_starting_waves(self):
        for wave,_,_,bonus in start_screen.OPTIONS:
            events=[]
            f=practice(wave,events,bonus)
            ship=f.falcon
            aster=ship.asteroids
            self.assertEqual(aster.finish,260 if wave<3 else 360)
            self.assertEqual(events[:2],[0x29,(0x1c,0x26,0x22)[wave-1]])
            f.advance((aster.finish-1)*P,435,340,True)
            count=aster.launches
            self.assertIn(0x20,events)
            f.advance(40*P,435,340,True)
            self.assertEqual((aster.launches,ship.stage),(count,'asteroids'))
            f.advance(P,435,340,True)
            self.assertEqual(ship.stage,'jump_entry')
            self.assertFalse(f.game_over)
            f.advance(P,435,340,True)
            self.assertEqual((ship.stage,f.score,f.jedi.mask),('jump',0,1))
            self.assertEqual(events[-2:],[0x07,0x4a])
            f.advance(69*P,435,340,True)
            self.assertEqual((ship.stage,events[-1]),('tally_entry',0x0a))
            f.advance(63*P,435,340,True)
            self.assertEqual((ship.stage,f.score,events[-1]),('tally',2500,0x0c))
            f.advance(P,435,340,True)
            self.assertEqual(f.score,2500+bonus)
            f.advance(64*P,435,340,True)
            self.assertEqual(ship.stage,'complete')
            self.assertTrue(f.display(True).vecs)
            f.advance(P,0,-104,True)
            self.assertEqual((f.phase,f.wave,f.score),('probes',wave+1,2500+bonus))
            self.assertEqual(events[-2:],[0x2e,0x0f if wave%2 else 0x0e])

    def test_completion_mask_and_timer(self):
        events=[]
        f=practice(events=events)
        f.jedi.mask=7
        f.falcon.stage='jump_entry'
        f.advance(P,0,-104)
        self.assertEqual((f.jedi.mask,f.jedi.timer,f.score),(15,jedi.TIMER_START,20000))
        self.assertEqual(events[-3:],[7,0x2a,0x4a])
        f.advance(197*P,0,-104)
        self.assertEqual((f.falcon.stage,f.score,f.jedi.timer),('complete',22500,jedi.TIMER_START))
