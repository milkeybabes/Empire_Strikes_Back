"""Score qualification, entry and replay without external reference data."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from game import falcon, high_scores as hs, hoth, hud, postgame as pg, roster, run
from game.start_screen import Session


def centre(k):
    x,y=hs.KEYS[k]
    return x+8,y+12


def shoot(entry,key):
    return entry.update(pg.TICK,*centre(key),True)


class Scores(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)/'nested'/'scores.json'
        self.b=hs.Board(self.path)

    def test_default_vectors(self):
        self.assertEqual(list(roster.live_segments(self.b,0)),list(roster.segments()))
        self.assertEqual(list(hud.segments(1,self.b)),list(hud.segments(1)))
        self.assertEqual(list(hoth.hud_segments(0,board=self.b)),list(hoth.hud_segments(0)))

    def test_cutoff_ties_and_top(self):
        self.assertIsNone(self.b.insert(5489))
        e=self.b.insert(5490)
        self.assertEqual((e.index,self.b.first,len(self.b.rows)),(24,15,25))
        self.assertEqual(shoot(e,hs.END),0x38)
        e=self.b.insert(285353)
        self.assertEqual((e.index,self.b.first,self.b.rows[1].name),(0,0,'OBI'))

    def test_key_centres_and_edges(self):
        for i in range(len(hs.KEYS)):
            x,y=centre(i)
            self.assertEqual(hs.target(x,y),i)
            self.assertEqual(hs.target(x+23,y+8),i)
            self.assertIsNone(hs.target(x+16,y+16))
            self.assertIsNone(hs.target(x,y-24))
            self.assertEqual(hs.target(x,y,3),None if i<hs.RUB else i)

    def test_hover_and_edit(self):
        e=self.b.insert(100000)
        e.update(.1,*centre(13),False)
        self.assertEqual((e.slot,e.record.name),(0,'M  '))
        self.assertEqual([shoot(e,k) for k in [13,1,24]],[0x3f]*3)
        self.assertEqual((e.slot,e.key,e.record.name),(3,hs.END,'MAX'))
        self.assertEqual(shoot(e,hs.RUB),0x3b)
        self.assertEqual((e.slot,e.record.name),(2,'MA '))
        shoot(e,3)
        self.assertFalse(self.path.exists())
        self.assertEqual(shoot(e,hs.END),0x38)
        self.assertEqual(self.b.previous,'MAC')
        self.assertEqual(self.b.insert(9000).record.name,'MAC')

    def test_volatile_and_saved(self):
        e=self.b.insert(5500)
        shoot(e,5)
        shoot(e,hs.END)
        e=self.b.insert(1100000,True)
        for k in (1,0,2,hs.END):shoot(e,k)
        self.assertEqual(len(json.loads(self.path.read_text())),10)
        self.assertEqual(self.b.rows[0],hs.Record('A B',1100000,True))
        restored=hs.Board(self.path)
        self.assertEqual(restored.rows[:10],self.b.rows[:10])
        self.assertEqual(restored.rows[10:],hs.Board().rows[10:])
        self.assertNotEqual(restored.rows[10:],self.b.rows[10:])

    def test_invalid_file_preserved(self):
        self.path.parent.mkdir()
        self.path.write_text('bad')
        with patch('builtins.print'):
            board=hs.Board(self.path)
        shoot(board.insert(500000),hs.END)
        self.assertEqual(self.path.read_text(),'bad')

    def test_scroll_limits(self):
        for i in range(22):self.b.scroll(1,-350)
        self.assertEqual(self.b.first,15)
        for i in range(22):self.b.scroll(1,350)
        self.assertEqual(self.b.first,0)

    def test_timeout_is_ram_only(self):
        s=Session(self.b)
        pg.finish(s,hoth.Flight(score=450000),0)
        self.assertEqual(s.drain_audio(),(0x13,0x31))
        pg.step(s,1,639*pg.TICK,*centre(13),False)
        self.assertEqual(s.mode,'initials')
        pg.step(s,2,pg.TICK,0,0,False)
        self.assertEqual(s.mode,'attract')
        self.assertEqual(self.b.rows[0].name,'M  ')
        self.assertFalse(self.path.exists())

    def test_practice_is_isolated(self):
        s=Session(self.b)
        pg.finish(s,hoth.Flight(score=300000),0,practice=True)
        pg.step(s,1,.1,*centre(hs.END),True)
        self.assertEqual(s.mode,'attract')
        self.assertEqual(self.b.rows,hs.Board().rows)
        self.assertFalse(self.path.exists())


class Replay(unittest.TestCase):
    def test_wave_two_death(self):
        sounds=[]
        f=hoth.Flight(2,score=3221,sound=sounds.append)
        f.damage.count=0
        f.take_hit()
        f.advance(8*pg.TICK,0,0)
        self.assertEqual(sounds[-1],0x1a)
        frame=f.display().vecs
        f.advance(32*pg.TICK,0,0)
        self.assertNotEqual(frame,f.display().vecs)
        self.assertAlmostEqual(f.dead_audio_age,pg.DEFEAT)
        s=Session()
        s.credits=1
        pg.finish(s,f,2)
        self.assertEqual(s.mode,'attract')
        self.assertEqual(s.drain_audio(),(0x13,0x1e,0x30))
        self.assertEqual(s.board.first,15)
        s.trigger(3)
        self.assertEqual((s.mode,s.credits),('select',0))

    def test_audio_handoff(self):
        from game import audio
        from tests.test_audio import Mixer
        sound=audio.CommandAudio(Mixer())
        s=Session()
        f=hoth.Flight(score=6000)
        sound.play(0x2e)
        sound.play(0x1a)
        sound.play(0x0a)
        sound.play(0x4d)
        pg.finish(s,f,0)
        context=(None,12,s.mode,s)
        run.sync_audio_context(sound,(f,12,'done',s),context,s)
        self.assertEqual((sound.speech_command,sound.music_command),(0x1a,0x31))
        self.assertFalse(sound.pending or sound.active)
        pg.step(s,1,.1,*centre(hs.END),True)
        run.sync_audio_context(sound,context,(None,12,s.mode,s),s)
        self.assertIsNone(sound.music_command)
        self.assertIn(0x38,sound.active.values())

    def test_space_death(self):
        sounds=[]
        f=hoth.Flight(sound=sounds.append)
        falcon.practice(f)
        f.damage.count=0
        f.take_hit()
        f.advance(pg.DEFEAT,0,0)
        self.assertEqual(sounds[-1],0x1b)
        s=Session()
        pg.finish(s,f,2)
        self.assertEqual(s.drain_audio(),(0x13,0x30))
        self.assertEqual(s.mode,'attract')

    def test_paid_initials_return(self):
        s=Session()
        pg.finish(s,hoth.Flight(score=5490),0)
        self.assertTrue(pg.display(s,1,0,0).vecs)
        s.coin()
        for i,key in enumerate([1,2,3,hs.END]):pg.step(s,i,.1,*centre(key),True)
        self.assertEqual(s.mode,'attract')
        self.assertEqual(s.drain_audio(),(0x13,0x31,0x3f,0x3f,0x3f,0x38))
        self.assertEqual(s.board.rows[-1].name,'ABC')
        self.assertTrue(run.scene(12,board=s.board).vecs)
        s.trigger(5)
        self.assertEqual(s.mode,'select')

    def test_advanced_start(self):
        s=Session()
        f=hoth.Flight(4,score=90000)
        f.last_wave=(3,83000)
        f.knight=True
        pg.finish(s,f,0)
        pg.step(s,1,.1,*centre(hs.END),True)
        self.assertEqual(s.mode,'advance')
        self.assertTrue(pg.display(s,2,0,-180).vecs)
        pg.step(s,2,.1,0,-180,True)
        self.assertTrue(s.offer_extended)
        s.coin()
        pg.step(s,3,.1,100,-180,True)
        self.assertEqual(s.mode,'advance')
        pg.step(s,4,.1,0,-180,True)
        self.assertEqual((s.mode,s.wave,s.bonus,s.credits),('done',4,83000,0))
        retry=hoth.Flight(s.wave,start_bonus=s.bonus)
        pg.finish(s,retry,5)
        self.assertEqual(s.mode,'advance')
        pg.step(s,5+pg.OFFER+.1,.1,0,-180,False)
        self.assertEqual((s.mode,s.offer),('attract',None))

    def test_requires_jedi_and_completion(self):
        for knight,last_wave in [(False,(3,15000)),(True,(2,5000)),(True,None)]:
            s=Session()
            f=hoth.Flight()
            f.knight,f.last_wave=knight,last_wave
            pg.finish(s,f,0)
            self.assertEqual(s.mode,'attract')
