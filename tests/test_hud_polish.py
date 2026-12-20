"""Regression coverage for the score field and credited attract geometry."""
from collections import Counter
import unittest
from game import hud, hoth, run, start_screen, vg


class HUDPolishTests(unittest.TestCase):
    def test_original_score_positions(self):
        # AVG game captures 700 (00), 2000 (5,110), 2500 (15,260).
        self.assertEqual(list(hud.score_segments(0)),[tuple(q) for q in hoth.A['score0']])
        for score,left,right in ((89,-65.7890625,-58.328125),
                                 (5110,-74.7421875,-57.58203125),
                                 (15260,-79.21875,-57.58203125)):
            with self.subTest(score=score):
                strokes=list(hud.score_segments(score))
                self.assertEqual(min(min(q[0],q[2]) for q in strokes),left)
                self.assertEqual(max(max(q[0],q[2]) for q in strokes),right)

    def test_score_inside_frame(self):
        for score in (0,1,9,10,99,100,999,1000,15525,100000,250000,999999,1000000,12345678,999999999):
            with self.subTest(score=score):
                strokes=list(hud.score_segments(score))
                for x,y,u,v,*_ in strokes:
                    self.assertTrue(-85.6640625 < min(x,u) <= max(x,u) < -55.78125)
                    self.assertTrue(105.5859375 < min(y,v) <= max(y,v) < 114.55078125)
                self.assertFalse(Counter(strokes)-Counter(map(tuple,hoth.hud_segments(0,score=score))))

    def test_credit_reference_geometry(self):
        # Native full-size prompt on row 384, one row below the score box.
        for credits in (1,2):
            strokes=list(start_screen.credit_segments(credits,0))
            prompt=[q for q in strokes if q[4]==3]
            self.assertEqual(len(prompt),65)
            self.assertEqual(min(min(q[0],q[2]) for q in prompt),-61.7578125)
            self.assertEqual(max(max(q[0],q[2]) for q in prompt),61.7578125)
            self.assertEqual(min(min(q[1],q[3]) for q in prompt),95.625)
            self.assertEqual(max(max(q[1],q[3]) for q in prompt),101.6015625)
            credit=[q for q in strokes if q[4]==7]
            self.assertEqual(min(min(q[1],q[3]) for q in credit),107.578125)
            self.assertEqual(min(min(q[0],q[2]) for q in credit),-25.8984375)

    def test_overlay_preserves_non_message_vectors(self):
        for t in (0,2,21,30,55,83,115,150):
            with self.subTest(t=t):
                d=run.scene(12,t,False)
                before=Counter(d.vecs)
                start_screen.credits_overlay(d,1,0)
                addition=vg.DisplayList()
                start_screen.draw(addition,start_screen.credit_segments(1,0))
                remaining=Counter(d.vecs)-Counter(addition.vecs)
                removed=before-remaining
                self.assertFalse(remaining-before)
                self.assertIn(sum(removed.values()),(66,73))
                for x,y,u,v,*_ in removed:
                    self.assertLess(max(abs(x),abs(u)),165*hud.Q*start_screen.SX)
                self.assertFalse(Counter(addition.vecs)-Counter(d.vecs))
