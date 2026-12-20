import unittest,math
from game import hoth_original as rom,bolo,vg
from game.math3d import Camera
from game.mathbox_view import MathboxView
from game.laser import Q,SX,SY


class MathboxProjectionTests(unittest.TestCase):
    def test_original_captured_center(self):
        # Record 1631, $4D84/$4D86/$4D88 -> $4D80/$4D82.
        self.assertTrue(rom.view_cone((554,422,495)))
        self.assertEqual(rom.project86((554,422,495)),(389,457))
        self.assertEqual(MathboxView(Camera()).anchor((554,422,495)),(389*Q*SX,353*Q*SY))
    def test_strict_cone(self):
        for p in ((1,0,0),(0,0,0),(-1,0,0),(200,200,0),(200,0,-200),(200,-201,0)):
            self.assertFalse(rom.view_cone(p))
            self.assertIsNone(MathboxView(Camera()).anchor(p))
        self.assertTrue(rom.view_cone((200,-199,199)))
    def test_signed_division(self):
        self.assertEqual(rom.project86((1024,-255,255)),(-128,127))
        with self.assertRaises(ValueError):rom.project86((0,1,1))
    def test_fixed_transform_bank(self):
        c=Camera();c.fr.roll(math.pi/2);c.pos=(100,50,20)
        self.assertEqual(MathboxView(c).to_cam((110,70,50)),(10,-30,20))
    def test_rounded_rotation(self):
        rows=((16384,0,0),(0,16384,0),(0,0,16384))
        self.assertEqual(rom.rotate_xy_q14(rows,16384,0),((0,16384,0),(-16384,0,0),(0,0,16384)))
        self.assertEqual(rom.rotate_xy_q14(((1,0,8),),0,8192),((1,0,8),))
    def test_live_bolo_links_use_projected_words(self):
        c=Camera();b=bolo.Bolo(c,(0,-104));b.advance(2*bolo.UPDATE_PERIOD)
        d=vg.DisplayList();b.draw(d,c)
        view=MathboxView(c);center=view.anchor(b.center)
        expected=[(*center,*view.anchor(p)) for p,*_ in b.endpoints(c)]
        links=[v[:4] for v in d.vecs if v[4]==vg.PALETTE[vg.WHITE] and v[5]==112/255]
        self.assertEqual(len(links),2)
        for obs,pred in zip(links,expected):
            for a,z in zip(obs,pred):self.assertAlmostEqual(a,z)
        self.assertNotEqual(center,c.world_to_screen(b.center))
    def test_launch_fixed_basis(self):
        c=Camera();c.fr.roll(.15);target=(120*Q*SX,(-104+27)*Q*SY)
        b=bolo.Bolo(c,target)
        self.assertEqual(b.velocity,rom.transform_host((1536,360,81),tuple(zip(c.fr.f,c.fr.r,c.fr.u))))

if __name__=='__main__':unittest.main()
