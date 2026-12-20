"""Wall-clock AVI capture of the displayed game, with a timing sidecar.

The bounded worker queue keeps disk writes off the gameplay thread. Output
uses a 60 Hz timeline, holding the last observed image over missed slots.
No fixed-step or fast-forward recording mode is used: real stutter is evidence.
"""
import csv
from datetime import datetime
from pathlib import Path
from queue import Queue, Empty, Full
from threading import Thread, Event
from game.avi import AviWriter, FPS, SIZE

FIELDS = ('frame','elapsed_ms','frame_interval_ms','loop_interval_ms','simulation_dt_ms',
          'scene_ms','draw_ms','flip_ms','capture_copy_ms','queue_accepted','queue_depth',
          'page','phase','mouse_x','mouse_y','sim_time','sim_acc','bank','heading_deg',
          'cursor_x','cursor_y','vectors','window_w','window_h','viewport_w','viewport_h',
          'render_heading_deg','render_bank_deg','turn_residue','turn_command_rate_deg_s',
          'wave','base_difficulty','entry_hardness','probe_difficulty','transmission_difficulty',
          'falcon_stage','score','shields')

class Recording:
    def __init__(self, path, queue_size=16):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.csv_path = self.path.with_suffix('.csv')
        self.log = self.csv_path.open('x', newline='', encoding='utf-8')
        try:
            self.writer = AviWriter(self.path)
        except BaseException:
            self.log.close(); self.csv_path.unlink(); raise
        self.csv = csv.writer(self.log); self.csv.writerow(FIELDS)
        self.queue = Queue(maxsize=queue_size)
        self.stop = Event(); self.error = None
        self.origin = None; self.last_time = None
        self.frames = 0; self.dropped = 0; self.held = 0; self.coalesced = 0
        self.thread = Thread(target=self._run, name='ESB AVI writer', daemon=True)
        self.thread.start()

    @classmethod
    def new(cls, folder):
        return cls(Path(folder)/datetime.now().strftime('esb_%Y%m%d_%H%M%S_%f.avi'))

    def submit(self, timestamp, rgb, **fields):
        if self.error is not None:
            raise OSError(f'AVI writer failed: {self.error}')
        if self.origin is None: self.origin = timestamp
        elapsed = timestamp - self.origin
        interval = 0 if self.last_time is None else timestamp-self.last_time
        self.last_time = timestamp
        accepted = True
        try: self.queue.put_nowait((elapsed, rgb))
        except Full: self.dropped += 1; accepted = False
        fields.update(frame=self.frames, elapsed_ms=round(elapsed*1000, 4),
                      frame_interval_ms=round(interval*1000, 4),
                      queue_accepted=int(accepted), queue_depth=self.queue.qsize())
        self.csv.writerow([fields.get(k, '') for k in FIELDS]); self.frames += 1

    def _run(self):
        # Keep the pending image for its own time slot. Later images in the
        # same slot replace it; gaps hold the preceding real displayed image.
        pending = None; slot = 0
        try:
            while not self.stop.is_set() or not self.queue.empty():
                try: elapsed, rgb = self.queue.get(timeout=.05)
                except Empty: continue
                target = max(slot, int(elapsed*FPS+.5))
                if pending is None:
                    pending = rgb; slot = 0
                if target == slot:
                    if elapsed != 0: self.coalesced += 1
                    pending = rgb
                else:
                    for i in range(target-slot): self.writer.write(pending)
                    self.held += max(0, target-slot-1)
                    pending = rgb; slot = target
            if pending is not None:
                # Keep duration through the last presented frame, even if a
                # full queue prevented it from being stored.
                end = max(slot, int((self.last_time-self.origin)*FPS+.5))
                for i in range(end-slot+1): self.writer.write(pending)
                self.held += end-slot
        except Exception as exc:
            self.error = exc
        finally:
            try: self.writer.close()
            except Exception as exc: self.error = self.error or exc

    def close(self):
        self.stop.set(); self.thread.join(); self.log.close()
        if self.error is not None: raise OSError(f'AVI writer failed: {self.error}')
        return (f'{self.path}: {self.writer.frames_total} video frames; '
                f'{self.frames} displayed frames, {self.held} held slots, '
                f'{self.coalesced} coalesced, {self.dropped} queue drops. Timing: {self.csv_path}')
