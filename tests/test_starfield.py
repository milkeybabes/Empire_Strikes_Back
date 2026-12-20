import unittest
from game import starfield as s
from game import run
class DirectionTests(unittest.TestCase):
    def test_motion(self):
        star=(3000,400,300);x,y=s.project(star)
        a,b=s.project(s.move(star,'roster'));self.assertGreater(a,x);self.assertGreater(b,y)
        a,b=s.project(s.move(star,'title'));self.assertGreater(a,x);self.assertLess(b,y)
        for mode in ('scoring','credits'):
            a,b=s.project(s.move(star,mode));self.assertEqual(a,x);self.assertLess(b,y)
        a,b=s.project(s.move(star,'instructions'));self.assertGreater(a,x);self.assertEqual(b,y)
    def test_boundary_no_reset(self):
        _,events,_=s.schedule('attract'); offset=0
        for name,duration in s.PHASES[:-1]:
            offset+=duration
            self.assertEqual(s.points_at(offset-1e-5),s.points_at(offset+1e-5))
        self.assertEqual(s.points_at(s.CYCLE-1e-5),s.points_at(s.CYCLE+1e-5))
        self.assertNotEqual(s.points_at(0),s.points_at(s.CYCLE))
        self.assertEqual(len(events),sum(len(s.schedule(name)[1]) for name,_ in s.PHASES))
    def test_seek(self):
        t=90.;a=s.points_at(t);s.points_at.cache_clear();s._fields.clear()
        self.assertEqual(a,s.points_at(t));s.points_at.cache_clear();s.points_at(1)
        self.assertEqual(a,s.points_at(t))
    def test_render_modes(self):
        for page,mode in ((11,'roster'),(10,'title'),(13,'scoring'),(14,'instructions'),(15,'credits'),(12,'attract')):
            t=5.;self.assertEqual(len(run.scene(page,t).vecs)-len(run.scene(page,t,False).vecs),len(s.points_at(t,mode)))
if __name__=='__main__':unittest.main()
