"""Rebel Force Roster, latch 1 $DEE2–$E48D. Native score storage and input."""
from dataclasses import dataclass
import json
from pathlib import Path
import tempfile

# $E48E, 25 records of three initials and four packed decimal bytes.
FACTORY = (
    ('OBI',285353),('WAN',170936),('HAN',154650),('MLH',140212),('GJR',127645),
    ('NLA',113710),('ROB',100175),('DAR',88614),('JED',75800),('DES',62436),
    ('   ',50612),('HRR',49870),('AIO',45225),('LVW',40715),('LEE',39312),
    ('YR ',35025),(' AM',32190),('A A',27515),('VRR',22282),('EAG',19852),
    ('LLO',15056),('LSL',12375),('ATI',9082),('RON',8780),(' N ',5490))
LETTERS = ' ABCDEFGHIJKLMNOPQRSTUVWXYZ'
RUB, END = 27, 28
# $E374. Baselines in unscaled AVG coordinates.
KEYS = ((284,-188),) + tuple((-292,-92-48*i) for i in range(9)) + tuple(
    (-244+48*i,-476) for i in range(12)) + tuple(
    (284,-428+48*i) for i in range(5)) + ((284,-140),(284,-92))
SAVE = Path(__file__).resolve().parents[1]/'save'/'esb_scores.json'


@dataclass(frozen=True)
class Record:
    name: str
    score: int
    knight: bool = False


class Board:
    def __init__(self,path=None):
        self.path=Path(path) if path else None
        self.rows=[Record(*v) for v in FACTORY]
        self.previous='   '
        self.first=0
        self.scroll_delay=0.
        if self.path:
            try:
                raw=json.loads(self.path.read_text(encoding='utf8'))
                if not isinstance(raw,list) or len(raw)!=10:raise ValueError('expected ten records')
                saved=[Record(*v) for v in raw]
                for r in saved:
                    if (not isinstance(r.name,str) or len(r.name)!=3 or any(ch not in LETTERS for ch in r.name)
                        or type(r.knight)!=bool or type(r.score)!=int or not 0<=r.score<=99999999):
                        raise ValueError('invalid score record')
                if any(a.score<b.score for a,b in zip(saved,saved[1:]+self.rows[10:11])):
                    raise ValueError('scores out of order')
                self.rows[:10]=saved
            except FileNotFoundError:pass
            except (OSError,ValueError,TypeError) as exc:
                print(f'[Roster] Using factory scores in memory. Cannot load {self.path} ({exc})')
                self.path=None

    def save(self):
        # $E458 copies precisely 70 bytes. Keep ranks 11–25 in RAM.
        if not self.path:return
        tmp=None
        try:
            self.path.parent.mkdir(exist_ok=True,parents=True)
            with tempfile.NamedTemporaryFile('w',encoding='utf8',dir=self.path.parent,delete=False) as out:
                tmp=Path(out.name)
                json.dump([(r.name,r.score,r.knight) for r in self.rows[:10]],out,indent=2)
            tmp.replace(self.path)
        except OSError as exc:
            print(f'[Roster] Scores remain in memory. Save failed ({exc})')
            if tmp:
                try:tmp.unlink(missing_ok=True)
                except OSError:pass

    def position(self,score):
        return next((i for i,r in enumerate(self.rows) if score>=r.score),25)

    def insert(self,score,knight=False):
        i=self.position(score)
        if i==25:
            # $E235 reaches all 25 rows before $DF3A clamps the first row.
            self.first=15
            return None
        self.rows.insert(i,Record(self.previous,score,knight))
        self.rows.pop()
        self.first=min(15,max(0,i-5))
        return Entry(self,i)

    def scroll(self,dt,y):
        # $E0B3..$E0E5. The first visit can move one row per three updates.
        self.scroll_delay=max(0.,self.scroll_delay-dt)
        if not self.scroll_delay and abs(y)>320:
            self.first=min(15,max(0,self.first+(1 if y<0 else -1)))
            self.scroll_delay=3*.08126984


def target(x,y,slot=0):
    """$E2B3. Use screen coordinates, with the cockpit offset removed."""
    hit=None
    for key in range(RUB if slot==3 else 0,len(KEYS)):
        a,b=KEYS[key]
        dx,dy=abs(round(x)-8-a),abs(round(y)-12-b)
        if max(dx,dy)<24 and dx+dy<32:hit=key
    return hit


class Entry:
    def __init__(self,board,index):
        self.board=board
        self.index=index
        self.slot=0
        self.key=LETTERS.index(board.previous[0])
        self.elapsed=0.
        self.finished=False

    @property
    def record(self):
        return self.board.rows[self.index]

    def update(self,dt,x,y,trigger):
        if self.finished:return
        self.elapsed+=max(0.,dt)
        k=target(x,y,self.slot)
        if k is not None:self.key=k
        name=list(self.record.name)
        if self.key<RUB:name[self.slot]=LETTERS[self.key]
        command=None
        if trigger:
            if self.key==RUB:
                if self.slot<3:name[self.slot]=' '
                self.slot=max(0,self.slot-1)
                name[self.slot]=' '
                command=0x3b
            elif self.key==END:
                self.board.previous=''.join(name)
                self.board.save()
                self.finished=True
                return 0x38
            else:
                self.slot+=1
                self.key=END if self.slot==3 else LETTERS.index(name[self.slot])
                command=0x3f
        self.board.rows[self.index]=Record(''.join(name),self.record.score,self.record.knight)
        # $74D4..$74F3 clears the entry pointer without calling $E458.
        if self.elapsed+1e-9>=640*.04876:self.finished=True
        return command
