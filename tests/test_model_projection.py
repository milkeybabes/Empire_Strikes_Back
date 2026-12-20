"""Stage 02AQ: original model 31 projection and draw path."""
import unittest
from game import bolo, vg, hoth_original as rom
from game.mathbox_view import MathboxView
from game.math3d import Camera
from game.laser import Q,SX,SY

IDENTITY=((16384,0,0),(0,16384,0),(0,0,16384))
# Captured RAM 1631, and displayed model drawings at 1635. The source
# coordinates are independent of the native camera adapter.
SAVED=((-15754,4390,966),(-4495,-15387,-3383),(0,-3518,16002))
VIEW=((-15456,5284,1274),(-5435,-15026,-3622),(0,-3839,15928))
ORIGIN=(554,422,495)
LEFT=((97,177),(82,197),(69,192),(82,181),(69,177),(-166,352),(-197,322),(-164,285),(-196,261))
RIGHT=((176,177),(216,192),(211,197),(216,177),(211,181),(534,308),(534,336),(534,253),(534,276))

class ModelProjection(unittest.TestCase):
    def test_compose_identity(self):
        self.assertEqual(rom.compose40(IDENTITY,VIEW),VIEW)
        self.assertEqual(rom.compose40(SAVED,IDENTITY),tuple(zip(*SAVED)))

    def test_capture_left_and_right_models(self):
        for angle,r,anchor,expected in ((223,-682,(1019,-77,478),LEFT),(33,682,(1074,862,497),RIGHT)):
            m=rom.compose40(rom.rotate_xy_q14(SAVED,bolo.sin_word(angle),bolo.sin_word(angle+64)),VIEW)
            p=rom.transform50((0,r,0),m,ORIGIN)
            self.assertEqual(p,anchor)
            self.assertEqual(tuple(rom.model_vertex(v,m,p) for v in bolo.ART['points']),expected)

    def test_original_clamps(self):
        self.assertEqual(rom.model_vertex((0,0,0),IDENTITY,(512,900,900)),(534,728))
        self.assertEqual(rom.model_vertex((0,0,0),IDENTITY,(512,-900,-900)),(-534,-532))
        self.assertEqual(rom.model_vertex((0,0,0),IDENTITY,(512,200,-300)),(200,-300))

    def test_unsigned_divisor_behind_camera(self):
        # Not the generic near-plane gate. Negative signed depth enters the
        # original divider as a raw unsigned word, and is not discarded.
        self.assertEqual(rom.model_vertex((0,0,0),IDENTITY,(-200,100,-100)),(0,0))

    def test_model_draw_retains_all_edges(self):
        view=MathboxView(Camera());dl=vg.DisplayList()
        view.model31(dl,(1074,862,497),rom.compose40(rom.rotate_xy_q14(SAVED,bolo.sin_word(33),bolo.sin_word(97)),VIEW),bolo.ART['points'],bolo.ART['edges'],4)
        self.assertEqual(len(dl.vecs),18)
        for v,(a,b,c) in zip(dl.vecs,bolo.ART['edges']):
            expected=(*view.screen_xy(RIGHT[a]),*view.screen_xy(RIGHT[b]))
            self.assertEqual(v[:4],expected)
            self.assertEqual(v[4],vg.PALETTE[c or 5])
            self.assertEqual(v[5],(112 if c else 223)/255)

    def test_live_path_uses_composed_camera_basis(self):
        c=Camera();c.fr.roll(.23);b=bolo.Bolo(c,(10,-104));b.advance(2*bolo.UPDATE_PERIOD)
        c.fr.yaw(.07);view=MathboxView(c);dl=vg.DisplayList();b.draw(dl,c,2)
        center=view.to_cam(b.center);expected=[]
        for p,m in b.camera_endpoints(view):
            if rom.view_cone(p):
                view.model31(expected_dl:=vg.DisplayList(),p,m,bolo.ART['points'],bolo.ART['edges'],2)
                expected.extend(expected_dl.vecs)
        self.assertEqual(len(expected),36)
        self.assertEqual(dl.vecs[:len(expected)],expected)
        self.assertEqual(len(dl.vecs),38)
        self.assertTrue(rom.view_cone(center))

if __name__=='__main__':unittest.main()
