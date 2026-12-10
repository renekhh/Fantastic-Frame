#!/usr/bin/env python3
"""
Livestream der Fanbox-Kamera im Browser (MJPEG, laeuft auf PC, Mac, iPhone, Android).

    python3 livestream.py                 # 1280x720, 15 Bilder/s
    python3 livestream.py --aufloesung 1920x1080 --fps 10
Ansehen: http://fanbox.local:8080        Beenden: Strg+C

- The camera (and the red LED ring = recording indicator) only runs while at
  least one browser is watching; it stops a few seconds after the last viewer leaves.
- /foto.jpg returns the current frame as a single picture.
- Only reachable inside the home network (no password yet - comes in stage 3).
"""
import argparse
import io
import sys
import threading
import time
import http.server
import socket
import socketserver
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "zeitraffer"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "kaminfeuer"))

PAGE = """<!doctype html><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Fanbox Live</title>
<style>body{{margin:0;background:#000;color:#ddd;font-family:sans-serif;text-align:center}}
img{{max-width:100%;max-height:92vh}}a{{color:#9cf}}</style>
<p>&#128308; LIVE &middot; Fanbox &middot; {res} @ {fps} fps &middot; <a href="/foto.jpg" download>Foto speichern</a></p>
<img src="/stream.mjpg">"""


class FrameBuffer(io.BufferedIOBase):
    """Receives JPEG frames from the encoder, wakes up waiting clients."""

    def __init__(self):
        self.frame = None
        self.cond = threading.Condition()

    def write(self, buf):
        with self.cond:
            self.frame = bytes(buf)
            self.cond.notify_all()
        return len(buf)


class Camera:
    """Starts camera + LED on the first viewer, stops after the last one left."""

    def __init__(self, size, fps, led_brightness, demo=False):
        self.size, self.fps, self.demo = size, fps, demo
        self.buffer = FrameBuffer()
        self.viewers = 0
        self.lock = threading.Lock()
        self.running = False
        self.stop_timer = None
        from zeitraffer import RecordingLed
        self.led = RecordingLed(led_brightness)
        self.cam = None

    # -- viewer bookkeeping
    def join(self):
        with self.lock:
            self.viewers += 1
            if self.stop_timer:
                self.stop_timer.cancel()
                self.stop_timer = None
            if not self.running:
                self._start()

    def leave(self):
        with self.lock:
            self.viewers -= 1
            if self.viewers <= 0 and self.running:
                self.stop_timer = threading.Timer(5.0, self._stop_if_idle)
                self.stop_timer.start()

    def _stop_if_idle(self):
        with self.lock:
            if self.viewers <= 0 and self.running:
                self._stop()

    # -- camera control
    def _start(self):
        self.led.__enter__()                       # recording indicator ON first
        if self.demo:
            threading.Thread(target=self._demo_loop, daemon=True).start()
        else:
            from picamera2 import Picamera2
            from picamera2.encoders import MJPEGEncoder
            from picamera2.outputs import FileOutput
            self.cam = Picamera2()
            cfg = self.cam.create_video_configuration(
                main={"size": self.size}, controls={"FrameRate": self.fps})
            self.cam.configure(cfg)
            self.cam.start_recording(MJPEGEncoder(), FileOutput(self.buffer))
        self.running = True
        print(f"{time.strftime('%H:%M:%S')}  Stream gestartet (Aufnahme-LED an)")

    def _stop(self):
        if self.cam:
            self.cam.stop_recording()
            self.cam.close()
            self.cam = None
        self.running = False
        self.led.__exit__()
        print(f"{time.strftime('%H:%M:%S')}  Kein Zuschauer mehr - Kamera aus (LED aus)")

    def _demo_loop(self):                           # test without camera (PC / CI)
        from PIL import Image, ImageDraw
        i = 0
        while self.running or i == 0:
            img = Image.new("RGB", self.size, (20, 20, 40))
            ImageDraw.Draw(img).text((20, 20), f"DEMO {i}", fill=(255, 200, 0))
            out = io.BytesIO()
            img.save(out, "JPEG")
            self.buffer.write(out.getvalue())
            i += 1
            time.sleep(1 / self.fps)

    def close(self):
        with self.lock:
            if self.running:
                self._stop()


def make_handler(camera, res, fps):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, ctype, data):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                return self._send(200, "text/html; charset=utf-8",
                                  PAGE.format(res=res, fps=fps).encode())
            if self.path == "/foto.jpg":
                camera.join()
                try:
                    frame = self._next_frame(timeout=8)
                finally:
                    camera.leave()
                if frame is None:
                    return self._send(503, "text/plain", b"Kein Bild von der Kamera")
                return self._send(200, "image/jpeg", frame)
            if self.path == "/stream.mjpg":
                camera.join()
                try:
                    self.send_response(200)
                    self.send_header("Cache-Control", "no-cache, private")
                    self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=FRAME")
                    self.end_headers()
                    while True:
                        frame = self._next_frame(timeout=10)
                        if frame is None:
                            break
                        self.wfile.write(b"--FRAME\r\nContent-Type: image/jpeg\r\n")
                        self.wfile.write(f"Content-Length: {len(frame)}\r\n\r\n".encode())
                        self.wfile.write(frame + b"\r\n")
                except (BrokenPipeError, ConnectionResetError):
                    pass
                finally:
                    camera.leave()
                return None
            return self._send(404, "text/plain", b"Nicht gefunden")

        def _next_frame(self, timeout):
            buf = camera.buffer
            with buf.cond:
                old = buf.frame
                buf.cond.wait_for(lambda: buf.frame is not None and buf.frame is not old,
                                  timeout=timeout)
                return buf.frame if buf.frame is not old or old is None else None
    return Handler


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class Server6(Server):
    """IPv6 + IPv4 at once - browsers often reach 'fanbox.local' via IPv6."""
    address_family = socket.AF_INET6

    def server_bind(self):
        try:
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        except OSError:
            pass
        super().server_bind()


def make_server(port, handler):
    try:
        return Server6(("::", port), handler)
    except OSError:                      # no IPv6 on this machine -> IPv4 only
        return Server(("", port), handler)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Livestream der Fanbox-Kamera")
    ap.add_argument("--aufloesung", default="1280x720", help="z. B. 1280x720 oder 1920x1080")
    ap.add_argument("--fps", type=int, default=15)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--led-helligkeit", type=float, default=0.3)
    ap.add_argument("--demo", action="store_true", help="Testbild statt Kamera")
    a = ap.parse_args(argv)
    w, h = (int(v) for v in a.aufloesung.lower().split("x"))

    if not a.demo:
        try:
            import picamera2  # noqa: F401
        except ImportError:
            sys.exit("Picamera2 fehlt. Einmalig installieren:\n"
                     "  sudo apt-get install -y python3-picamera2 --no-install-recommends")

    cam = Camera((w, h), a.fps, a.led_helligkeit, demo=a.demo)
    srv = make_server(a.port, make_handler(cam, f"{w}x{h}", a.fps))
    print(f"Livestream bereit: http://fanbox.local:{a.port}   (Beenden mit Strg+C)")
    print("Kamera und Aufnahme-LED laufen nur, solange jemand zuschaut.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nBeendet.")
    finally:
        cam.close()
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
