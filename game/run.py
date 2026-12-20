"""The Empire Strikes Back | native Python arcade translation."""
import argparse,json,time,math
from game.recording import Recording
from game.screenshots import save_capture
from game.vector_capture import FrameTrace, AudioTrace, save_trace
from game.avi import SIZE as AVI_SIZE
from pathlib import Path
from game import vg
from game import logo
from game import crawl
from game import hud
from game import starfield
from game import roster
from game import scoring
from game import instructions
from game.viewport import layout, from_pixel
from game import cabinet, bezel
from game import start_screen as boot
from game import hoth, audio, high_scores, postgame
HERE=Path(__file__).resolve().parent.parent
ASSETS=HERE/'assets'
DATA=json.loads((ASSETS/'esb_assets.json').read_text())
FONT=vg.Font(DATA['font'])
PICTURES=json.loads((ASSETS/'esb_pictures.json').read_text())

ATTRACT_LENGTH=roster.DURATION+scoring.TITLE_END_GAP+scoring.OBSERVED_DURATION+instructions.DURATION+instructions.CREDITS_DURATION

def scene(page,elapsed=0,preview_stars=True,star_elapsed=None,star_mode=None,board=None):
    if star_elapsed is None:star_elapsed=elapsed
    if star_mode is None:star_mode={12:"attract",11:"roster",10:"title",13:"scoring",14:"instructions",15:"credits"}.get(page,"title")
    dl=vg.DisplayList()
    if page==18:return hoth.preview(elapsed)
    if page==16:return boot.menu(elapsed)
    if page==17:return boot.intro(elapsed,preview_stars)
    if page==12:
        title_length=scoring.TITLE_END_GAP
        length=ATTRACT_LENGTH
        cycle=int(elapsed/length)
        t=elapsed%length
        if t<roster.DURATION:
            if cycle==0:return scene(11,t,preview_stars,star_elapsed,star_mode,board)
            if preview_stars:starfield.draw(dl,star_elapsed,star_mode)
            roster.draw(dl,t,board=board)
            roster.draw_hud_repeat(dl,t,board)
            return dl
        t-=roster.DURATION
        if t<title_length:
            if preview_stars:starfield.draw(dl,star_elapsed,star_mode)
            logo.draw(dl,logo.step_at(t))
            crawl.draw(dl,t-crawl.LOGO_OFFSET)
            hud.draw(dl,t,board)
            return dl
        t-=title_length
        if t<scoring.OBSERVED_DURATION:return scene(13,t,preview_stars,star_elapsed,star_mode,board)
        t-=scoring.OBSERVED_DURATION
        if t<instructions.DURATION:return scene(14,t,preview_stars,star_elapsed,star_mode,board)
        return scene(15,t-instructions.DURATION,preview_stars,star_elapsed,star_mode,board)
    if page in (14,15):
        credit=page==15
        t=elapsed%(instructions.CREDITS_DURATION if credit else instructions.DURATION)
        if preview_stars:starfield.draw(dl,star_elapsed,star_mode)
        instructions.draw(dl,t,credit)
        instructions.draw_hud(dl,t,credit,board)
        return dl
    if page==13:
        t=elapsed%scoring.OBSERVED_DURATION
        if preview_stars:starfield.draw(dl,star_elapsed,star_mode)
        scoring.draw(dl,t)
        scoring.draw_hud(dl,t,board)
    elif page==11:
        t=elapsed%roster.DURATION
        if preview_stars:starfield.draw(dl,star_elapsed,star_mode)
        roster.draw(dl,t,board=board)
        roster.draw_hud(dl,t,board)
    elif page==10:
        t=elapsed%(crawl.LOGO_OFFSET+crawl.DURATION+1.0)
        if preview_stars:starfield.draw(dl,star_elapsed,star_mode)
        logo.draw(dl,logo.step_at(t))
        crawl.draw(dl,t-crawl.LOGO_OFFSET)
        hud.draw(dl,t,board)
    elif page==1:
        FONT.center(dl,'ESB VECTOR FONT AUDIT',470,vg.WHITE,1.5)
        for i,(key,g) in enumerate(DATA['slots'].items()):
            col,row=i%9,i//9; x=-440+col*110;y=330-row*143
            for a,b,c,d in g['strokes']:dl.line(x+3*a,y+3*b,x+3*c,y+3*d,vg.TURQ)
            FONT.draw(dl,key,x,y-38,vg.GREEN,.8)
    elif page==2:
        FONT.center(dl,'ESB CRAWL TEXT AUDIT',470,vg.WHITE,1.25)
        for i,line in enumerate(DATA['crawl']):
            FONT.center(dl,line['text'],240-i*70,vg.GREEN,1.15)
    elif page==6:
        logo.draw(dl,logo.step_at(elapsed%(logo.DURATION+1.0)))
    elif page==7:
        logo.draw(dl,30)
    elif page==8:
        t=elapsed%(crawl.LOGO_OFFSET+crawl.DURATION+1.0)
        logo.draw(dl,logo.step_at(t))
        crawl.draw(dl,t-crawl.LOGO_OFFSET)
    elif page==9:
        crawl.draw(dl,elapsed%(crawl.DURATION+1.0))
    else:
        pic=PICTURES[page-3]; strokes=pic['strokes']
        FONT.center(dl,pic['title'],470,vg.WHITE,1.4)
        xs=[p for l in strokes for p in (l[0],l[2])];ys=[p for l in strokes for p in (l[1],l[3])]
        cx=(min(xs)+max(xs))/2;cy=(min(ys)+max(ys))/2
        scale=min(850/max(1,max(xs)-min(xs)),730/max(1,max(ys)-min(ys)))
        for x,y,u,v,z,stat in strokes:dl.line((x-cx)*scale,(y-cy)*scale-30,(u-cx)*scale,(v-cy)*scale-30,vg.TURQ)
        FONT.center(dl,f'{len(strokes)} VECTORS',-480,vg.GREEN,1.0)
    return dl

def svg(page,path,elapsed=None,preview_stars=True):
    if elapsed is None:elapsed=8 if page in (13,14,15) else (crawl.LOGO_OFFSET+crawl.TIMES[158]+0.1 if page in (8,10) else crawl.TIMES[158]+0.1 if page==9 else logo.step_time(30))
    d=scene(page,elapsed,preview_stars); lines=[]
    for x,y,u,v,c,b in d.vecs:
        color='#%02x%02x%02x'%c
        lines.append(f'<line x1="{(x+512)*.9375:.3f}" y1="{(576-y)*.625:.3f}" x2="{(u+512)*.9375:.3f}" y2="{(576-v)*.625:.3f}" stroke="{color}" stroke-opacity="{b}"/>')
    Path(path).write_text('<svg xmlns="http://www.w3.org/2000/svg" width="960" height="720" viewBox="0 0 960 720"><rect width="960" height="720" fill="black"/><g stroke-width="1.4" stroke-linecap="round">'+''.join(lines)+'</g></svg>\n')

def sync_audio_context(sound,previous,context,session):
    """Keep the paid-start speech FIFO intact across normal menu transitions.

    Context includes session identity so reset / A always clear old audio.
    Drain one-shot commands after clearing a stale context, before flyby cues.
    """
    changed=context!=previous
    current,page,mode,owner=context
    commands=session.drain_audio()
    if changed:
        preflight=('attract','select','instructions','intro')
        continuous=(previous is not None and page==12 and previous[1]==12
                    and owner is previous[3] and previous[2] in preflight
                    and mode in preflight)
        if previous and previous[0] is not None and page==12 and mode in ('attract','initials','advance') and 0x13 in commands:
            getattr(sound,'end_play',sound.stop)()
        elif not continuous:sound.stop()
    if page==12:
        for command in commands:sound.play(command)
    if changed and (page==12 and mode=='intro' or page==17):
        sound.play(0x2F);sound.play(0x47)
    return changed

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--page',type=int,choices=range(1,19),default=12);p.add_argument('--svg',type=Path);p.add_argument('--time',type=float,default=None,help='Preview elapsed seconds for SVG export');p.add_argument('--no-stars',action='store_true',help='Disable hardware-PRNG starfield preview');p.add_argument('--avi',type=Path,help='Start real-time AVI capture to this file');p.add_argument('--mute',action='store_true',help='Disable sound');p.add_argument('--vector-capture',action='store_true',help='Save an attributed vector/audio-command JSON beside each gameplay F12 screenshot')
    p.add_argument('--bezel',action=argparse.BooleanOptionalAction,default=None,help='Override saved bezel setting')
    a=p.parse_args()
    if a.svg:
        target = HERE/'docs'/'previews'/a.svg if a.svg.parent == Path('.') and not a.svg.is_absolute() else a.svg
        target.parent.mkdir(parents=True, exist_ok=True)
        svg(a.page,target,a.time,not a.no_stars);return
    import pygame
    pygame.mixer.pre_init(48000,-16,1,512)
    config=cabinet.Settings.load()
    if a.bezel is not None:config.bezel=a.bezel
    size=(1280,720) if config.bezel else (1024,768)
    pygame.init()
    sound=audio.create(pygame,a.mute)
    config.apply_volume(pygame)
    screen=pygame.display.set_mode(size,pygame.RESIZABLE)
    page=a.page
    start=pygame.time.get_ticks()
    clock=pygame.time.Clock()
    full=False
    if a.vector_capture:sound=AudioTrace(sound)
    last_frame_trace=None;last_frame_page=page
    pygame.mouse.set_visible(False)  # Use only the native vector targeting reticle.
    title='The Empire Strikes Back  |  F2 Settings   F10 Bezel   F11 Fullscreen'
    pygame.display.set_caption(title)
    session=boot.Session(high_scores.Board(high_scores.SAVE)); running=True; flight=None; last_now=time.perf_counter()
    capture=None; audio_context=None; paused=False
    def stop_capture():
        nonlocal capture
        if capture is not None:
            writer,capture=capture,None
            try:print('[AVI] Saved '+writer.close(),flush=True)
            except OSError as exc:print('[AVI] Recording error: '+str(exc),flush=True)
        pygame.display.set_caption(title)
    def start_capture(path=None):
        nonlocal capture
        try:
            capture=Recording(path) if path else Recording.new(HERE/'recordings')
            pygame.display.set_caption(title+' [REC]')
            print(f'[AVI] Recording {capture.path} (640x480, 60 fps, real-time, video only)',flush=True)
        except OSError as exc:print('[AVI] Cannot start: '+str(exc),flush=True)
    menu_seconds=0.
    if a.avi is not None:start_capture(a.avi)
    try:
        while running:
            now=pygame.time.get_ticks()/1000
            rect,_=layout(screen.get_size(),config.bezel); mx,my=from_pixel(rect,*pygame.mouse.get_pos()); ax,ay=mx/boot.SX,my/boot.SY
            render_now=time.perf_counter();raw_dt=render_now-last_now;dt=max(0.,min(.25,raw_dt));last_now=render_now
            session.update(now)
            px,py=ax/hud.Q,ay/hud.Q
            post=page==12 and session.mode in ('initials','advance')
            fire_tap=False;cable_tap=False;field_start=None
            settings_opened=False
            for e in pygame.event.get():
                if e.type==pygame.QUIT:running=False
                elif e.type==pygame.MOUSEBUTTONDOWN and e.button==1 and post:
                    fire_tap=True
                    click_x,click_y=from_pixel(rect,*e.pos)
                    px,py=click_x/(boot.SX*hud.Q),click_y/(boot.SY*hud.Q)
                elif e.type==pygame.MOUSEBUTTONDOWN and e.button==1 and page==12 and session.mode!='done':
                    click_x,click_y=from_pixel(rect,*e.pos)
                    session.trigger(now,click_x/boot.SX,click_y/boot.SY)
                elif e.type==pygame.MOUSEBUTTONDOWN and e.button==1:
                    fire_tap=True
                elif e.type==pygame.MOUSEBUTTONDOWN and e.button==3:
                    cable_tap=True
                elif e.type==pygame.KEYDOWN:
                    if e.key==pygame.K_ESCAPE:running=False
                    elif e.key==pygame.K_F2:
                        # Freeze both absolute-time screens and accumulated flight time.
                        before=pygame.time.get_ticks()
                        if not paused:sound.pause()
                        config,running=cabinet.edit(pygame,screen,FONT,config)
                        config.apply_volume(pygame)
                        if not paused:sound.resume()
                        delay=pygame.time.get_ticks()-before
                        menu_seconds+=delay/1000
                        start+=delay
                        session.start+=delay/1000
                        last_now=time.perf_counter()
                        last_frame_trace=None
                        settings_opened=True
                        break
                    elif e.key==pygame.K_F10:
                        config.bezel=not config.bezel
                        config.save()
                        last_frame_trace=None
                    elif e.key==pygame.K_F5 and (page==18 or (page==12 and session.mode=='done')):
                        paused=not paused
                        if paused:sound.pause()
                        else:sound.resume()
                    elif e.key==pygame.K_F3:session=boot.Session(high_scores.Board(high_scores.SAVE));flight=None;page=12;start=pygame.time.get_ticks();audio_context=None
                    elif e.key==pygame.K_5 and page==12:session.coin()
                    elif post and e.key in (pygame.K_RETURN,pygame.K_SPACE):fire_tap=True
                    elif post and e.key not in (pygame.K_F8,pygame.K_F11,pygame.K_F12):continue
                    elif e.key==pygame.K_k and page==12 and session.mode=='attract':
                        demo=hoth.Flight(score=max(100000,session.board.rows[-1].score))
                        postgame.finish(session,demo,now,practice=True)
                        post=True
                    elif e.key in (pygame.K_RETURN,pygame.K_SPACE) and page==12 and session.mode!='done':session.trigger(now,ax,ay)
                    elif e.key in (pygame.K_1,pygame.K_2,pygame.K_3) and page==12 and session.mode=='select':session.choose(now,e.key-pygame.K_1+1)
                    elif e.key in (pygame.K_RETURN,pygame.K_SPACE):fire_tap=True
                    elif e.key in (pygame.K_LCTRL,pygame.K_RCTRL):cable_tap=True
                    elif e.key==pygame.K_b and flight is not None and (page==18 or (page==12 and session.mode=='done')):flight.test_fireballs=not flight.test_fireballs;pygame.display.set_caption('The Empire Strikes Back | Forced probe shots: '+('ON' if flight.test_fireballs else 'OFF'))
                    elif e.key==pygame.K_h:page=18;flight=hoth.Flight(jedi_dip=config.dip,sound=sound.play);start=pygame.time.get_ticks()
                    elif e.key==pygame.K_g:
                        page=18;flight=hoth.Flight(jedi_dip=config.dip,sound=sound.play)
                        field_start=flight;start=pygame.time.get_ticks()
                    elif e.key==pygame.K_f:
                        page=18;flight=hoth.Flight(jedi_dip=config.dip,sound=sound.play)
                        flight.enter_walkers();flight.generator.position=400;flight.generator.remaining=0
                        flight.enter_hideout();start=pygame.time.get_ticks()
                    elif e.key==pygame.K_w:page=18;flight=hoth.Flight(jedi_dip=config.dip,sound=sound.play);flight.enter_walkers();start=pygame.time.get_ticks()
                    elif e.key==pygame.K_t:page=18;flight=hoth.Flight(jedi_dip=config.dip,sound=sound.play);flight.practice_walkers();start=pygame.time.get_ticks()
                    elif e.key==pygame.K_j:page=18;flight=hoth.Flight(jedi_dip=config.dip,sound=sound.play);flight.practice_jedi();start=pygame.time.get_ticks()
                    elif e.key==pygame.K_y:page=18;flight=hoth.Flight(jedi_dip=config.dip,sound=sound.play);flight.practice_walkers(1800);start=pygame.time.get_ticks()
                    elif e.key==pygame.K_d:page=16;start=pygame.time.get_ticks()
                    elif e.key==pygame.K_e:page=17;start=pygame.time.get_ticks()
                    elif e.key==pygame.K_1:page=1
                    elif e.key==pygame.K_2:page=2
                    elif e.key==pygame.K_3:page=3
                    elif e.key==pygame.K_4:page=4
                    elif e.key==pygame.K_5:page=5
                    elif e.key==pygame.K_6:page=6;start=pygame.time.get_ticks()
                    elif e.key==pygame.K_7:page=7
                    elif e.key==pygame.K_8:page=8;start=pygame.time.get_ticks()
                    elif e.key==pygame.K_9:page=9;start=pygame.time.get_ticks()
                    elif e.key==pygame.K_0:page=10;start=pygame.time.get_ticks()
                    elif e.key==pygame.K_r:page=11;start=pygame.time.get_ticks()
                    elif e.key==pygame.K_s:page=13;start=pygame.time.get_ticks()
                    elif e.key==pygame.K_i:page=14;start=pygame.time.get_ticks()
                    elif e.key==pygame.K_c:page=15;start=pygame.time.get_ticks()
                    elif e.key==pygame.K_a:page=12;session=boot.Session(session.board);flight=None;start=pygame.time.get_ticks()
                    elif e.key==pygame.K_F8:
                        if capture is None:start_capture()
                        else:stop_capture()
                    elif e.key==pygame.K_F11:
                        if not full:size=screen.get_size()
                        full=not full;screen=pygame.display.set_mode((0,0) if full else size,pygame.FULLSCREEN if full else pygame.RESIZABLE)
                        pygame.mouse.set_visible(False);last_frame_trace=None
                    elif e.key==pygame.K_F12:
                        try:
                            path=save_capture(HERE/'screenshots',last_frame_page,
                                lambda file,name: pygame.image.save(screen,file,name))
                            print(f'[F12] Saved {path}',flush=True)
                            if last_frame_trace is not None and tuple(last_frame_trace['window_size'])==screen.get_size():
                                tracepath=save_trace(path,last_frame_trace)
                                print(f'[F12] Saved {tracepath}',flush=True)
                        except (OSError,ValueError,pygame.error) as exc:
                            print(f'[F12] Screenshot error: {exc}',flush=True)
            if settings_opened:continue
            keys=pygame.key.get_pressed();fire=bool(fire_tap or pygame.mouse.get_pressed()[0] or keys[pygame.K_SPACE] or keys[pygame.K_RETURN])
            cable=bool(cable_tap or pygame.mouse.get_pressed()[2] or keys[pygame.K_LCTRL] or keys[pygame.K_RCTRL])
            if post and session.mode in ('initials','advance'):
                postgame.step(session,now,dt,px,py,fire_tap)
                if session.mode=='attract':start=pygame.time.get_ticks()
            elapsed=(pygame.time.get_ticks()-start)/1000
            if page==11 or (page==12 and session.mode=='attract' and elapsed%ATTRACT_LENGTH<roster.DURATION):
                session.board.scroll(dt,py)
            playing=page==18 or (page==12 and session.mode=='done')
            if playing and flight is None:
                flight=hoth.Flight(session.wave,jedi_dip=config.dip,start_bonus=session.bonus,sound=sound.play) if page==12 else hoth.Flight(jedi_dip=config.dip,sound=sound.play)
            if playing:flight.board=session.board
            current=flight if playing else None
            context=(current,page,session.mode if page==12 else None,session if page==12 else None)
            if sync_audio_context(sound,audio_context,context,session):
                audio_context=context;paused=False
            if field_start is not None and current is field_start:hoth.falcon.practice(current)
            sound.update()
            scene_start=time.perf_counter()
            frame_trace=FrameTrace() if a.vector_capture and playing else None
            screen.fill((0,0,0))
            (ox,oy,w,h),border=layout(screen.get_size(),config.bezel)
            d=vg.DisplayList() if playing or (page==12 and session.mode!='attract') else scene(page,elapsed,not a.no_stars,board=session.board)
            if page==12:
                if session.mode in ('initials','advance'):d=postgame.display(session,now,px,py)
                elif session.mode=='select':d=boot.menu(now-session.start,ax,ay)
                elif session.mode=='intro':d=boot.intro(now-session.start,not a.no_stars)
                elif session.mode=='instructions':d=scene(14,now-session.start,not a.no_stars,board=session.board)
                elif session.mode=='done':
                    if not paused:flight.advance(dt,mx,my,fire,cable)
                    d=flight.display(smooth=True,trace=frame_trace)
                elif session.credits:boot.credits_overlay(d,session.credits,now,session.board)
            elif page==18:
                if not paused:flight.advance(dt,mx,my,fire,cable)
                d=flight.display(smooth=True,trace=frame_trace)
            elif page==16:d=boot.menu((pygame.time.get_ticks()-start)/1000,ax,ay)
            draw_start=time.perf_counter()
            # Preserve raw AVG coordinates; crop only at the monitor aperture.
            screen.set_clip((ox,oy,w,h))
            for x,y,u,v,c,b in d.vecs:
                a1=(ox+(x+512)*w/1024,oy+(576-y)*h/1152);a2=(ox+(u+512)*w/1024,oy+(576-v)*h/1152)
                col=tuple(round(k*b) for k in c)
                if a1==a2:
                    px,py=map(round,a1)
                    if ox<=px<ox+w and oy<=py<oy+h:screen.set_at((px,py),col)
                else:pygame.draw.aaline(screen,col,a1,a2)
            screen.set_clip(None)
            # Retain the unmasked playfield for the AVI. F12 sees the window.
            clean_frame=None
            if border:
                left,top,bw,bh=border
                try:
                    overlay=bezel.artwork(bw,bh)
                    if capture is not None:clean_frame=screen.subsurface((ox,oy,w,h)).copy()
                    screen.blit(overlay,(left,top))
                except (pygame.error,OSError,ValueError) as exc:
                    print(f'[Bezel] Disabled ({exc})')
                    config.bezel=False
            flip_start=time.perf_counter();pygame.display.flip();presented=time.perf_counter()
            last_frame_page=page
            last_frame_trace=frame_trace.presented((ox,oy,w,h),screen.get_size(),sound.events,presented) if frame_trace is not None else None
            if capture is not None:
                try:
                    # Capture exactly the displayed game viewport, excluding letterbox bars.
                    # No second game render or changes to the simulation clock.
                    image=pygame.transform.smoothscale(clean_frame if clean_frame is not None else screen.subsurface((ox,oy,w,h)),AVI_SIZE)
                    rgb=pygame.image.tobytes(image,'RGB')
                    f=flight if page==18 or (page==12 and session.mode=='done') else None
                    # The old log sampled the latest simulation state, not
                    # the interpolated camera used for presentation.
                    # Hoth yaw and bank do not describe the new automatic space view.
                    ground_flight=f if f and f.phase not in ('escape','falcon') else None
                    old=ground_flight.render_previous if ground_flight and not f.game_over else None
                    u=max(0.,min(1.,f.acc/hoth.DT)) if old and old.phase==f.phase else 1.
                    render_yaw=(old.heading+(f.motion.world_yaw-old.heading)*u) if u<1 else (f.motion.world_yaw if f else 0.)
                    render_bank=(old.bank+(f.motion.world_bank-old.bank)*u) if u<1 else (f.motion.world_bank if f else 0.)
                    capture.submit(presented-menu_seconds,rgb,loop_interval_ms=round(raw_dt*1000,4),
                        simulation_dt_ms=round(dt*1000,4),scene_ms=round((draw_start-scene_start)*1000,4),
                        draw_ms=round((flip_start-draw_start)*1000,4),flip_ms=round((presented-flip_start)*1000,4),
                        capture_copy_ms=round((time.perf_counter()-presented)*1000,4),page=page,
                        phase=f.phase if f else session.mode,
                        wave=f.wave if f else '',base_difficulty=f.progress.base if f else '',
                        entry_hardness=f.progress.hardness if f else '',
                        probe_difficulty=f.probe_difficulty if f and f.phase=='probes' else '',
                        transmission_difficulty=f.transmission_difficulty if f and f.phase=='probes' else '',
                        falcon_stage=f.falcon.stage if f and f.falcon else '',
                        score=f.score if f else '',shields=f.shields if f else '',
                        mouse_x=round(mx,3),mouse_y=round(my,3),
                        sim_time=round(f.t,6) if f else '',sim_acc=round(f.acc,6) if f else '',
                        bank=round(f.motion.world_bank/16,4) if ground_flight else '',
                        heading_deg=round(math.degrees(f.motion.world_yaw),4) if ground_flight else '',
                        cursor_x=f.x if f else '',cursor_y=f.y if f else '',vectors=len(d.vecs),
                        window_w=screen.get_width(),window_h=screen.get_height(),viewport_w=w,viewport_h=h,
                        render_heading_deg=round(math.degrees(render_yaw),6) if ground_flight else '',
                        render_bank_deg=round(render_bank/16,6) if ground_flight else '',
                        turn_residue=f.motion.residue if ground_flight else '',
                        turn_command_rate_deg_s=round(math.degrees(f.motion.turn_rate),6) if ground_flight else '')
                except (OSError,ValueError,pygame.error) as exc:
                    print('[AVI] Capture error: '+str(exc),flush=True);stop_capture()
            if playing and flight.game_over and flight.dead_audio_age>=postgame.DEFEAT:
                postgame.finish(session,flight,now,practice=page==18)
                page=12
                flight=None
                start=pygame.time.get_ticks()
            clock.tick(60)
    finally:
        stop_capture();sound.stop();pygame.quit()
if __name__=='__main__':main()
