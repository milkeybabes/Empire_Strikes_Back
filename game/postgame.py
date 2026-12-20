"""Latch 0 $72E4–$751E and latch 1 $DEE2–$E373, after the last hit."""
from game import hud, roster, start_screen as boot, vg
from game.high_scores import Board, END, KEYS, LETTERS, RUB
from game.laser import FIELD

TICK=2*FIELD
DEFEAT=40*TICK
OFFER=256*FIELD


def finish(session,flight,now,practice=False):
    """After the 40 defeat updates, select initials, advanced start or attract."""
    session._audio.append(0x13)
    if practice:
        # Shortcuts can start in space with a fresh ship. Use a temporary table.
        board=Board()
        board.rows=list(session.board.rows)
        board.previous=session.board.previous
    else:
        board=session.board
    # $4BEE persists through a paid retry until the offer times out.
    knight=flight.knight or bool(flight.jedi.completed)
    if practice:
        session.offer=None
    elif knight and flight.last_wave:
        session.offer=flight.last_wave if flight.last_wave[0]>=3 else None
    session.offer_extended=False
    session.completed_wave=bool(flight.last_wave)
    session.earned_knight=knight
    session.final_score=flight.score%100000000  # four packed decimal bytes
    session.entry=board.insert(session.final_score,knight)
    session.final_wave=flight.progress.displayed
    session.start=now
    if session.entry:
        session.mode='initials'
        session._audio.append(0x31)
    elif session.offer:
        session.mode='advance'
    else:
        if flight.phase!='falcon':session._audio.append(0x1e)
        session._audio.append(0x30)
        session.mode='attract'


def planet(x,y):
    dx,dy=abs(x),abs(y+180)
    return dx<52 and dy<72 and dx+dy<80


def step(session,now,dt,x,y,trigger):
    if session.mode=='initials':
        entry=session.entry
        command=entry.update(dt,x,y,trigger)
        if command is not None:session._audio.append(command)
        if entry.finished:
            session.entry=None
            session.start=now
            session.mode='advance' if session.offer else 'attract'
    elif session.mode=='advance':
        if now-session.start>=OFFER:
            session.mode='attract'
            session.offer=None
            session.start=now
        elif trigger and planet(x,y):
            if session.credits:
                session.credits-=1
                wave,session.bonus=session.offer
                session.wave=wave+1
                session.mode='done'
                session.start=now
            elif not session.offer_extended:
                # $6B47 resets the counter to zero once, allowing time to coin up.
                session.start=now+OFFER
                session.offer_extended=True


def initials(entry):
    flash=1+int(entry.elapsed/TICK)%7
    for s,x,y,c in [('MESSAGE FROM REBEL COMMAND POST',-368,320,6),
                    ('YOUR STRENGTH FLOWS FROM THE FORCE',-404,280,flash),
                    ('BUT BEWARE OF THE DARK SIDE',-320,240,1),
                    ('SHOOT YOUR INITIALS',-224,120,2),
                    ('REBEL FORCE ROSTER',-212,0,flash),
                    ('JEDI KNIGHT',-120,-512,1)]:
        yield from hud.text(s,x,y,c)
    yield from roster.flag(-168,-512)
    yield from roster.rows(entry.board,entry.elapsed,entry)
    for i,(x,y) in enumerate(KEYS):
        c=7 if i==entry.key else 4
        if i>=RUB:
            yield from hud.text('RUB' if i==RUB else 'END',x-8,y,c,191/1024)
        else:
            yield from hud.text(LETTERS[i] if i else '_',x,y,c)


def advanced(session,age):
    wave,bonus=session.offer
    if not session.completed_wave:
        lines=[('YOU MUST COMPLETE ADVANCED WAVE',-368,160,7),
               ('AND EARN JEDI BONUS',-224,120,7),('TO START AT HIGHER WAVES',-284,80,7)]
    elif not session.earned_knight:
        lines=[('YOU MUST EARN JEDI BONUS',-284,140,7),('TO START AT HIGHER WAVES',-284,100,7)]
    else:
        lines=[('CONGRATULATIONS',-176,160,1+int(age/TICK)%7),
               ('ADVANCED WAVE FINISHED',-260,120,7),('AND JEDI BONUS EARNED',-248,80,7)]
    for s,x,y,c in lines+[('COUNTDOWN',-104,260,2),('YOU MAY START YOUR NEXT GAME ON',-368,0,4),
                    ('WAVE',-84,-64,4),('BONUS',-56,-300,1),
                    (str(wave+1),54,-64,4),(f'{bonus:,}',-78 if bonus<1000000 else -108,-340,4),
                    (f'{max(0,int((OFFER-age)/FIELD)//16):02d}',-16,200,4)]:
        yield from hud.text(s,x,y,c)
    for a,b,d,e,c,z in boot.ASSETS['planets'][57:110]:
        yield a,b+120*hud.Q,d,e+120*hud.Q,c,z


def display(session,now,x,y):
    dl=vg.DisplayList()
    age=now-session.start
    boot.draw(dl,boot.ASSETS['corners'])
    entry=session.entry
    board=entry.board if entry else session.board
    boot.draw(dl,hud.standings(board,session.final_score,True))
    boot.draw(dl,hud.score_segments(session.final_score))
    boot.draw(dl,hud.text('WAVE',364,504,4))
    boot.draw(dl,hud.text(str(session.final_wave),312,492,2,2*hud.Q))
    colour=1+int(age/FIELD)%7
    points=[(-344,424),(-224,424),(-224,460),(-344,460),(-344,424)]
    for (a,b),(d,e) in zip(points,points[1:]):
        dl.line(a*hud.Q*boot.SX,b*hud.Q*boot.SY,d*hud.Q*boot.SX,e*hud.Q*boot.SY,colour,112/255)
    boot.draw(dl,boot.credit_segments(session.credits,age) if session.credits else hud.centre_messages(int(age/TICK)))
    boot.draw(dl,initials(entry) if entry else advanced(session,age))
    boot.draw(dl,((a+x*hud.Q,b+y*hud.Q,d+x*hud.Q,e+y*hud.Q,6 if entry or planet(x,y) else 3,z)
                  for a,b,d,e,_,z in boot.ASSETS['cursor']))
    return dl
