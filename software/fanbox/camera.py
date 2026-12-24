"""Camera service: one Picamera2 instance, MJPEG frames shared by stream, photos and events.
The camera only runs while somebody needs it; while it runs the LED ring shows the
recording indicator."""
import collections
import io
import threading
import time


class FrameBuffer(io.BufferedIOBase):
    """Latest JPEG frame plus the last few seconds (pre-roll for motion videos)."""

    def __init__(self, history_s=3.0):
        self.frame = None
        self.seq = 0
        self.history_s = history_s
        self.history = collections.deque()          # (time, jpeg)
        self.cond = threading.Condition()

    def write(self, buf):
        now = time.time()
        with self.cond:
            self.frame = bytes(buf)
            self.seq += 1
            self.history.append((now, self.frame))
            while self.history and now - self.history[0][0] > self.history_s:
                self.history.popleft()
            self.cond.notify_all()
        return len(buf)

    def since(self, t):
        """Frames (time, jpeg) recorded at or after time t (only the last few seconds are kept)."""
        with self.cond:
            return [x for x in self.history if x[0] >= t]

    def next_frame(self, after_seq, timeout):
        with self.cond:
            ok = self.cond.wait_for(lambda: self.seq > after_seq, timeout=timeout)
            return (self.frame, self.seq) if ok else (None, after_seq)


class CameraService:
    def __init__(self, led, width=1280, height=720, fps=15, idle_off=8, sim=False, history_s=3.0):
        self.led, self.size, self.fps, self.idle_off, self.sim = led, (width, height), fps, idle_off, sim
        self.buffer = FrameBuffer(history_s)
        self.users = 0
        self.running = False
        self.lock = threading.Lock()
        self.timer = None
        self.cam = None
        self.error = None
        self._sim_stop = threading.Event()

    # ---------------------------------------------------------------- reference counting
    def acquire(self):
        with self.lock:
            self.users += 1
            if self.timer:
                self.timer.cancel()
                self.timer = None
            if not self.running:
                self._start()

    def release(self):
        with self.lock:
            self.users = max(0, self.users - 1)
            if self.users == 0 and self.running:
                self.timer = threading.Timer(self.idle_off, self._stop_if_idle)
                self.timer.daemon = True
                self.timer.start()

    def _stop_if_idle(self):
        with self.lock:
            if self.users == 0 and self.running:
                self._stop()

    def _start(self):
        self.led.recording_begin()             # indicator ON before the first frame
        try:
            if self.sim:
                self._sim_stop.clear()
                threading.Thread(target=self._sim_loop, daemon=True).start()
            else:
                from picamera2 import Picamera2
                from picamera2.encoders import MJPEGEncoder
                from picamera2.outputs import FileOutput
                self.cam = Picamera2()
                ctrl = {"FrameRate": self.fps}
                try:
                    # "Short" exposure: more gain, shorter shutter -> people walking by are not smeared
                    from libcamera import controls as lc
                    ctrl["AeExposureMode"] = lc.AeExposureModeEnum.Short
                except (ImportError, AttributeError):
                    pass
                cfg = self.cam.create_video_configuration(main={"size": self.size}, controls=ctrl)
                self.cam.configure(cfg)
                self.cam.start_recording(MJPEGEncoder(), FileOutput(self.buffer))
            self.running, self.error = True, None
        except Exception as e:                 # noqa: BLE001
            self.error = str(e)
            self.led.recording_end()
            self.cam = None
            raise

    def _stop(self):
        try:
            if self.cam:
                self.cam.stop_recording()
                self.cam.close()
        finally:
            self.cam = None
            self._sim_stop.set()
            self.running = False
            self.led.recording_end()

    def close(self):
        with self.lock:
            if self.running:
                self._stop()

    # ---------------------------------------------------------------- frames
    def photo(self, timeout=8):
        """Return one fresh JPEG (camera is started for it if necessary)."""
        self.acquire()
        try:
            seq = self.buffer.seq
            frame, seq = self.buffer.next_frame(seq, timeout)
            # skip a few frames after a cold start so exposure/AF can settle
            for _ in range(3 if self.users == 1 else 0):
                f2, seq = self.buffer.next_frame(seq, 2)
                frame = f2 or frame
            return frame
        finally:
            self.release()

    def live_frame(self, after_seq=0, timeout=6):
        """Next frame for the live view in single-picture mode (iPhone). The idle timer keeps
        the camera running between two requests, so this is fast after the first picture."""
        warm = self.running
        self.acquire()
        try:
            frame, seq = self.buffer.next_frame(after_seq if warm else self.buffer.seq, timeout)
            if not warm:                       # cold start: let the exposure settle a little
                for _ in range(3):
                    f2, seq = self.buffer.next_frame(seq, 2)
                    frame = f2 or frame
            return frame, seq
        finally:
            self.release()

    def _sim_loop(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            Image = None
        i = 0
        while not self._sim_stop.is_set():
            if Image:
                img = Image.new("RGB", self.size, (25, 20, 35))
                d = ImageDraw.Draw(img)
                d.ellipse([self.size[0] / 2 - 120, self.size[1] / 2 - 120,
                           self.size[0] / 2 + 120, self.size[1] / 2 + 120], outline=(90, 160, 190), width=8)
                d.text((20, 20), f"SIMULATION {time.strftime('%H:%M:%S')}  #{i}", fill=(255, 200, 0))
                out = io.BytesIO()
                img.save(out, "JPEG", quality=70)
                self.buffer.write(out.getvalue())
            else:
                self.buffer.write(b"\xff\xd8\xff\xd9")
            i += 1
            time.sleep(1 / self.fps)
