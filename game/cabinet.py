"""Local operator panel. Gameplay values feed the existing $4D7B paths."""
from dataclasses import dataclass, asdict, replace
import json
from pathlib import Path
import tempfile
from game import vg

SAVE=Path(__file__).resolve().parents[1]/'save'/'cabinet.json'
ROWS=(
    ('shields','STARTING SHIELDS',(2,3,4,5),('2','3','4','5')),
    ('base','DIFFICULTY BASE',(0,1,2,3),('0','1','2','3')),
    ('sequential','JEDI LETTERS',(True,False),('SEQUENTIAL','BY PHASE')),
    ('protection','JEDI PROTECTION',(True,False),('ON','OFF')),
    ('bezel','CABINET BEZEL',(False,True),('OFF','ON')),
    ('volume','VOLUME',tuple(range(11)),tuple(str(i) for i in range(11))),
)


@dataclass
class Settings:
    shields:int=4
    base:int=2
    sequential:bool=True
    protection:bool=True
    bezel:bool=False
    volume:int=10

    @property
    def dip(self):
        return 0xc0 | (self.sequential<<5) | ((not self.protection)<<4) | (self.base<<2) | (self.shields-2)

    def change(self,row,direction):
        name,_,vals,_=ROWS[row]
        index=vals.index(getattr(self,name))
        setattr(self,name,vals[(index+direction)%len(vals)])

    @classmethod
    def load(cls,path=None):
        path=path or SAVE
        try:
            data=json.loads(path.read_text(encoding='utf8'))
            result=cls(**data)
            for name,_,vals,_ in ROWS:
                v=getattr(result,name)
                if type(v)!=type(vals[0]) or v not in vals:raise ValueError(name)
            return result
        except FileNotFoundError:pass
        except (OSError,ValueError,TypeError) as err:
            print(f'[Cabinet] Using defaults ({err})')
        return cls()

    def save(self,path=None):
        path=path or SAVE
        temp=None
        try:
            path.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile('w',dir=path.parent,encoding='utf8',delete=False) as out:
                temp=Path(out.name)
                json.dump(asdict(self),out,indent=2)
            temp.replace(path)
        except OSError as exc:
            print(f'[Cabinet] Settings remain in memory ({exc})')
            if temp:
                try:temp.unlink(missing_ok=True)
                except OSError:pass

    def apply_volume(self,pygame):
        if pygame.mixer.get_init():
            for i in range(pygame.mixer.get_num_channels()):
                pygame.mixer.Channel(i).set_volume(self.volume/10)


def panel(font,settings,index):
    d=vg.DisplayList()
    frost=(153,217,240)
    orange=(255,131,71)
    font.center(d,'CABINET SETTINGS',430,vg.WHITE,1.64)
    font.center(d,'THE EMPIRE STRIKES BACK',365,frost,.91)
    for i,(name,label,values,text) in enumerate(ROWS):
        y=246-81*i
        if i==index:
            d.poly([(-430,y+14),(-444,y+27),(-444,y+1),(-430,y+14)],orange)
        c=orange if i==index else frost
        font.draw(d,label,-396,y,c,1.02)
        val=text[values.index(getattr(settings,name))]
        font.draw(d,val,396-font.width(val),y,orange if i==index else vg.WHITE)
    for y in (320,-210):d.line(-415,y,415,y,(44,118,160))
    font.center(d,'GAME OPTIONS APPLY TO THE NEXT FLIGHT',-278,vg.YELLOW,.81)
    font.center(d,'UP DOWN   SELECT      LEFT RIGHT   CHANGE',-364,frost,.8)
    font.center(d,'ENTER   SAVE     ESC   CANCEL     R   DEFAULTS',-434,vg.WHITE,.78)
    return d


def edit(pg,screen,font,original):
    """Modal, with the game clock and sound suspended by the caller."""
    pending=replace(original)
    index=0
    clock=pg.time.Clock()
    from game.viewport import fit
    while True:
        for ev in pg.event.get():
            if ev.type==pg.QUIT:return original,False
            if ev.type!=pg.KEYDOWN:continue
            k=ev.key
            if k==pg.K_ESCAPE:return original,True
            if k in (pg.K_RETURN,pg.K_KP_ENTER,pg.K_F2):
                pending.save()
                return pending,True
            if k==pg.K_r:pending=Settings()
            if k in (pg.K_UP,pg.K_DOWN):index=(index+(1 if k==pg.K_DOWN else -1))%len(ROWS)
            if k in (pg.K_LEFT,pg.K_RIGHT,pg.K_SPACE):pending.change(index,-1 if k==pg.K_LEFT else 1)
        screen.fill((3,9,19))
        ox,oy,w,h=fit(screen.get_size(),(4,3))
        for x,y,u,v,c,b in panel(font,pending,index).vecs:
            pg.draw.aaline(screen,c,(ox+(x+512)*w/1024,oy+(576-y)*h/1152),
                           (ox+(u+512)*w/1024,oy+(576-v)*h/1152))
        pg.display.flip()
        clock.tick(30)
