"""Original ESB $60/$86 arithmetic with a deliberately scoped host adapter.

Used by the bolo renderer only. Model 31 uses the original per-vertex
clamps; other scene projection remains unchanged.
"""
from game import hoth_original as rom, vg
from game.math3d import Camera, NEAR, vsub
from game.laser import Q,SX,SY


class MathboxView(Camera):
    def __init__(self, camera):
        super().__init__()
        self.pos,self.fr,self.shake=camera.pos,camera.fr,camera.shake
        self.bounds=camera.bounds
        self.rows=rom.q14_rows((self.fr.f,self.fr.r,self.fr.u))

    def to_cam(self,p):
        return rom.transform60(tuple(map(round,vsub(p,self.pos))),self.rows)

    def screen_words(self,c):
        return self.screen_xy(rom.project86(tuple(map(round,c))))

    def screen_xy(self,xy):
        x,y=xy
        return x*Q*SX+self.shake[0],(y+vg.VGOFFY)*Q*SY+self.shake[1]

    def proj(self,c):
        # Compatibility path for generic Camera calls. Model 31 uses
        # model_vertex and does not go through this near-plane gate.
        if c[0]<NEAR:return None
        return self.screen_words(c)

    def anchor(self,p):
        c=self.to_cam(p)
        return self.screen_words(c) if rom.view_cone(c) else None

    def link(self,dl,a,b,color,bright):
        # $98A9 uses previously projected anchor words, not 3D line clipping.
        pa,pb=self.anchor(a),self.anchor(b)
        if pa is None or pb is None:return
        seg=vg.clip_line(*pa,*pb,*self.bounds)
        if seg:dl.line(*seg,color,bright)

    def model31(self,dl,origin,matrix,points,edges,field):
        """D123 writer: all 18 edges between projected, clamped vertices.

        The display backend clips to its viewport, just as the arcade
        monitor crops the AVG output. Do not clip each edge in 3D.
        """
        p=[self.screen_xy(rom.model_vertex(v,matrix,origin)) for v in points]
        for a,b,color in edges:
            dl.line(*p[a],*p[b],color or 1+field%7,(112 if color else 223)/255)

    def link_anchors(self,dl,a,b,color,bright):
        if not (rom.view_cone(a) and rom.view_cone(b)):return
        pa,pb=self.screen_words(a),self.screen_words(b)
        # The original $98A9 writes raw AVG deltas, with no host clipping.
        dl.line(*pa,*pb,color,bright)
