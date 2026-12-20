import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from game import cabinet, falcon, hoth, hud, start_screen, viewport, walkers
from game.falcon_effects import Shot
from tests.test_asteroids import setup_target


class CabinetTests(TestCase):
    def test_defaults_and_switches(self):
        self.assertEqual(cabinet.Settings().dip,0xea)
        for v in range(64):
            cfg=cabinet.Settings(2+(v&3),(v>>2)&3,bool(v&32),not v&16)
            f=hoth.Flight(jedi_dip=cfg.dip)
            self.assertEqual((f.shields,f.progress.base,f.jedi.dip),(cfg.shields,cfg.base,0xc0|v))

    def test_menu_wrap(self):
        cfg=cabinet.Settings()
        for i,(_,_,values,_) in enumerate(cabinet.ROWS):
            for _ in values:cfg.change(i,1)
        self.assertEqual(cfg,cabinet.Settings())

    def test_settings_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'save'/'cabinet.json'
            cfg=cabinet.Settings(5,3,False,False,True,3)
            cfg.save(path)
            self.assertEqual(cabinet.Settings.load(path),cfg)
            with patch('builtins.print'):
                for bad in ['[]','{','{"volume":-1}','{"shields":6}','{"base":true}']:
                    path.write_text(bad)
                    self.assertEqual(cabinet.Settings.load(path),cabinet.Settings())

    def test_fifth_shield(self):
        f=hoth.Flight(jedi_dip=0xeb)
        for space in (False,True):
            if space:falcon.practice(f)
            vectors=f.display().vecs
            for sign in (1,-1):
                self.assertTrue(any(x==sign*210*hud.Q*hoth.SX and y==386*hud.Q*hoth.SY
                                    for x,y,*_ in vectors))

    def test_aperture_mouse_transform(self):
        for size in [(1920,1080),(1024,768),(1701,911),(720,1080)]:
            for use in (False,True):
                rect,art=viewport.layout(size,use)
                x,y,w,h=rect
                self.assertLessEqual(abs(3*w-4*h),7)
                self.assertEqual(art is not None,use)
                self.assertEqual(viewport.from_pixel(rect,x+w/2,y+h/2),(0,0))
                for k,(u,v) in enumerate(start_screen.CENTRES):
                    sx=x+w*(.5+u*hud.Q/250)
                    sy=y+h*(.5-v*hud.Q/280)
                    a,b=viewport.from_pixel(rect,sx,sy)
                    self.assertEqual(start_screen.target(a/start_screen.SX,b/start_screen.SY),
                                     k+1 if k<3 else 'instructions')

    def test_menu_octagon(self):
        q=hud.Q
        for x,y in start_screen.CENTRES:
            self.assertTrue(start_screen.target((x+51)*q,(y+28)*q))
            for dx,dy in ((51,29),(-52,0),(0,-72)):
                self.assertIsNone(start_screen.target((x+dx)*q,(y+dy)*q))


class LastCues(TestCase):
    def test_reset_then_latch(self):
        field=walkers.WalkerField()
        self.assertFalse(any(field.body_check(True) for _ in range(19)))
        self.assertFalse(field.body_check(False))
        self.assertEqual(field.body_counter,0)
        self.assertEqual([field.body_check(True) for _ in range(20)],[False]*19+[True])
        self.assertFalse(field.body_check(False))
        self.assertEqual(field.body_counter,128)

    def test_walker_practice(self):
        events=[]
        f=hoth.Flight(sound=events.append)
        f.practice_walkers()
        for _ in range(60):
            f.advance(hoth.DT,0,40,True)
            f.display()
        self.assertEqual(events.count(3),1)
        f.enter_walkers()
        self.assertEqual(f.walker_field.body_counter,0)

    def test_live_slot_handoff(self):
        events=[]
        f=hoth.Flight(sound=events.append)
        falcon.practice(f)
        s=f.falcon
        s.stage='field_entry'
        s.warnings.add(0x1d)
        s.shots[0]=Shot(0,(700,0,0))
        s.step(f,False)
        self.assertEqual(s.shot_display[0].state,'impact')
        self.assertEqual((f.shields,events.count(0x25)),(3,1))
        self.assertEqual(events[events.index(0x25)-1],0x13)
        for i in range(2):
            s.shots[0]=Shot(0,(700,0,0))
            s.step(f,False)
        self.assertEqual(events.count(0x27),1)
        self.assertEqual(events.count(0x25),1)

    def test_rock_has_separate_effect(self):
        events=[]
        f=hoth.Flight(sound=events.append)
        falcon.practice(f)
        setup_target(f)
        f.falcon.step(f,False)
        self.assertIn(0x49,events)
        self.assertNotIn(0x25,events)


class SuppliedBezel(TestCase):
    def test_transparency_and_registration(self):
        from game import bezel
        art=bezel.source()
        self.assertEqual(art.get_size(),(1920,1080))
        self.assertEqual(art.get_at((960,540)).a,0)
        self.assertEqual(art.get_at((100,540)).a,255)
        for size in ((1920,1080),(1280,720),(1024,768),(1680,1050)):
            (x,y,w,h),(left,top,bw,bh)=viewport.layout(size,True)
            overlay=bezel.artwork(bw,bh)
            for u,v in ((-408,552),(-344,460),(0,528),(467,528),(-292,-476),(284,-92)):
                px=round(x+w*(.5+u*hud.Q/250))-left
                py=round(y+h*(.5-v*hud.Q/280))-top
                self.assertLessEqual(overlay.get_at((px,py)).a,10)

    def test_all_initials_centres(self):
        from game import high_scores
        for size in ((1920,1080),(1280,720),(1024,768),(900,1450)):
            rect,_=viewport.layout(size,True)
            x,y,w,h=rect
            for i,(u,v) in enumerate(high_scores.KEYS):
                px=round(x+w*(.5+(u+8)*hud.Q/250))
                py=round(y+h*(.5-(v+12)*hud.Q/280))
                mx,my=viewport.from_pixel(rect,px,py)
                self.assertEqual(high_scores.target(mx/(hud.Q*start_screen.SX),
                                                    my/(hud.Q*start_screen.SY)),i)
