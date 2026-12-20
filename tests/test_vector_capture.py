import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from game import hoth, walker_projectile as wp
from game.vector_capture import AudioTrace, FrameTrace, save_trace


class VectorCaptureTests(unittest.TestCase):
    def test_group_coverage_and_unchanged_vectors(self):
        f=hoth.Flight(wave=3);f.enter_walkers();f.advance(.25,0,-104)
        shot=wp.WalkerProjectile((2600,0,0),3,'st');shot.explode(f.ground.camera,impact=True)
        f.fireballs=[shot]
        trace=FrameTrace();normal=f.display(smooth=True);tagged=f.display(smooth=True,trace=trace)
        self.assertEqual(normal.vecs,tagged.vecs)
        payload=trace.presented((80,0,1280,960),(1440,960),[(12,0x41),(19,0x3b),(21,0x4d)],20)
        self.assertEqual(payload['wave'],3)
        self.assertEqual(payload['vectors'],normal.vecs)
        groups=payload['groups'];self.assertEqual(groups[0]['start'],0)
        self.assertEqual(groups[-1]['end'],len(normal.vecs))
        self.assertTrue(all(a['end']==b['start'] for a,b in zip(groups,groups[1:])))
        g=next(g for g in groups if g['layer']=='enemy_projectile')
        self.assertEqual(g['object']['state'],'impact');self.assertEqual(g['object']['slot'],3)
        self.assertGreater(g['end'],g['start']);self.assertEqual([x['hex'] for x in payload['audio_commands']],['41','3B'])
    def test_audio_passthrough(self):
        class Sound:
            def __init__(self):self.played=[]
            def play(self,c):self.played.append(c)
            def stop(self):self.played.append('stop')
        s=Sound();a=AudioTrace(s);a.play(0x41);a.stop()
        self.assertEqual(s.played,[0x41,'stop']);self.assertEqual(a.events[0][1],0x41)
    def test_sidecar_exclusive_creation(self):
        with TemporaryDirectory() as tmp:
            png=Path(tmp)/'frame.png';png.write_bytes(b'png')
            p=save_trace(png,{'vectors':[]});self.assertEqual(p.name,'frame.vectors.json')
            with self.assertRaises(FileExistsError):save_trace(png,{'vectors':[1]})
            self.assertEqual(json.loads(p.read_text()),{'vectors':[]});self.assertEqual(png.read_bytes(),b'png')
