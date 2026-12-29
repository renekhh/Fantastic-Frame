"""Motion videos: the camera already delivers single JPEG frames - a clip is simply those
frames (plus the few seconds *before* the radar fired) put together into an MP4 with ffmpeg.

No audio, ever (Section 201 StGB) - ffmpeg only gets pictures."""
import shutil
import subprocess
import time
from pathlib import Path


class ClipWriter:
    """Writes frames at a fixed rate into a raw MJPEG file.
    Gaps (camera slower than `fps`) are filled by repeating the last frame, so the
    video plays in real time."""

    def __init__(self, path, fps):
        self.path, self.step = Path(path), 1.0 / fps
        self.f = open(self.path, "wb")
        self.next_t = None
        self.frames = 0
        self.last = None

    def add(self, t, jpeg):
        if self.next_t is None:
            self.next_t = t
        if self.last is not None:
            while t - self.next_t >= self.step / 2:    # fill a gap with the previous frame
                self.f.write(self.last)
                self.frames += 1
                self.next_t += self.step
        if t >= self.next_t - self.step / 2:
            self.f.write(jpeg)
            self.frames += 1
            self.next_t += self.step
        self.last = jpeg

    def close(self):
        self.f.close()


class BestFrame:
    """Keeps the frame with the most detail. JPEG size is a cheap but good sharpness hint:
    a smeared picture compresses much better than a sharp one."""

    def __init__(self):
        self.jpeg, self.size = None, -1

    def offer(self, jpeg):
        if jpeg and len(jpeg) > self.size:
            self.jpeg, self.size = jpeg, len(jpeg)


def ffmpeg_available():
    return shutil.which("ffmpeg") is not None


def encode_mp4(raw, out, fps, width=960, timeout=900):
    """MJPEG frames -> H.264 MP4 that plays on iPhone and in every browser.
    Runs with low priority so the live view and the LED ring stay smooth."""
    raw, out = Path(raw), Path(out)
    tmp = out.with_suffix(".tmp.mp4")
    cmd = ["nice", "-n", "10", "ffmpeg", "-y", "-loglevel", "error",
           "-f", "mjpeg", "-framerate", str(fps), "-i", str(raw),
           "-an",                                              # never any sound
           "-vf", f"scale='min({width},iw)':-2",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "27",
           "-threads", "2",                                    # leave CPU + RAM for the rest
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(tmp)]
    if not shutil.which("nice"):
        cmd = cmd[3:]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0 or not tmp.exists() or tmp.stat().st_size == 0:
        tmp.unlink(missing_ok=True)
        raise RuntimeError((r.stderr or "ffmpeg ohne Ausgabe").strip()[-300:])
    tmp.replace(out)
    return time.time() - t0
