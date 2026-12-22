#!/usr/bin/env python3
"""Run The Nuthacker in PRG32 QEMU with a scripted player.

Saves framebuffer screenshots (PNG), the firmware audio stream (WAV) and,
with --video, an MP4 preview of actual QEMU gameplay and audio (--seconds, 30 by
default, which is what the Cartridge Store's media check requires):

  scripts/qemu_preview.py --script smoke --out build/qemu-smoke
  scripts/qemu_preview.py --script preview60 --video --seconds 60 --out build/qemu-preview

Requirements: the PRG32 QEMU firmware built in $PRG32_REPO/build-qemu
(`python3 -m prg32 qemu build`), Espressif's qemu-riscv32, Pillow, and ffmpeg
for --video. QEMU uses the SDL display with SDL's offscreen driver (the
firmware waits for display refreshes) so no window opens. Espressif QEMU has
no `screendump`, so frames are read from the firmware framebuffer (through the
`g_vram` pointer, 320x240 RGB565) with QMP `pmemsave`.

Adapted from scripts/qemu_preview.py of The Trerrote Connection (PRG32
project family, MIT). The flash image is
copied to a temporary directory, so the PRG32 checkout is never modified.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PRG32 = Path(os.environ.get("PRG32_REPO", ROOT.parent / "PRG32")).resolve()
CONSOLE_PORT, AUDIO_PORT, QMP_PORT = 4532, 4531, 4533
RATE = 22050

# PRG32 QEMU UART keyboard: w/s/a/d directions, h = A, j = B, Enter = START.
# (Before PRG32 82b8925, which added C/D/L/R, it was j = A and k = B; with the
# old map, a held "gas" is now a held brake.) The firmware holds every key for
# 120 ms; a longer press is a stream of keys.
KEYS = {"left": "a", "right": "d", "up": "w", "down": "s", "a": "h", "b": "j", "start": "\r"}

# The firmware boots into its setup menu: choose "run cartridge", then cart0.
BOOT = [(7.0, "key", "a"), (1.5, "key", "a"), (2.0, "wait", None)]

# (delay seconds, action, argument). Actions: key, hold (key, seconds), chord
# (keys, seconds: several held together), shot, rec, wait, repeat (n: the
# previous n steps again, until the video is complete).
SCRIPTS = {
    # Boot, the title, a real game of chapter I (card, walk, jump, sword), pause.
    "smoke": [
        *BOOT,
        (2.0, "shot", "title"),
        (0.2, "key", "start"),
        (1.5, "shot", "card"),
        (1.2, "key", "a"),
        (1.0, "shot", "play"),
        (0.0, "hold", ("right", 2.0)),
        (0.0, "chord", (("right", "a"), 0.5)),
        (0.0, "hold", ("right", 1.0)),
        (0.0, "key", "b"),
        (0.3, "shot", "play2"),
        (0.2, "key", "start"),
        (0.6, "shot", "pause"),
    ],
    # A minute of the real thing: the title with the March, then the attract
    # mode, in which the game's own autopilot plays on the firmware: the
    # Nuremberg market, the Lake of Almond Milk and the battle with the Mouse King.
    "preview60": [
        *BOOT,
        (0.3, "rec", None),
        (4.0, "shot", "title60"),
        (9.0, "shot", "nuremberg60"),
        (8.0, "shot", "lake60"),
        (16.0, "shot", "boss60"),
        (12.0, "wait", None),
        (6.0, "wait", None),
        (0.0, "repeat", 2),
    ],
}


def find_qemu() -> str:
    env = os.environ.get("QEMU_BIN")
    if env:
        return env
    found = sorted(Path.home().glob(".espressif/tools/qemu-riscv32/*/qemu/bin/qemu-system-riscv32"))
    return str(found[-1]) if found else "qemu-system-riscv32"


def connect(port: int, proc: subprocess.Popen, timeout: float = 25) -> socket.socket:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"QEMU exited early ({proc.returncode})")
        s = socket.socket()
        try:
            s.connect(("127.0.0.1", port))
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            return s
        except ConnectionRefusedError:
            s.close()
            time.sleep(0.1)
    raise TimeoutError(f"port {port}")


class Qmp:
    def __init__(self, sock: socket.socket):
        self.f = sock.makefile("rw")
        self.f.readline()
        self.execute("qmp_capabilities")

    def execute(self, name: str, **arguments):
        msg = {"execute": name}
        if arguments:
            msg["arguments"] = arguments
        self.f.write(json.dumps(msg) + "\n")
        self.f.flush()
        while True:
            reply = json.loads(self.f.readline())
            if "return" in reply:
                return reply["return"]
            if "error" in reply:
                raise RuntimeError(reply["error"])


def framebuffer_address() -> int:
    elf = PRG32 / "build-qemu/PRG32.elf"
    nm = shutil.which("riscv32-esp-elf-nm")
    if not nm:
        found = sorted(Path.home().glob(".espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin/riscv32-esp-elf-nm"))
        nm = str(found[-1]) if found else "riscv32-esp-elf-nm"
    out = subprocess.run([nm, str(elf)], capture_output=True, text=True, check=True).stdout
    for line in out.splitlines():
        parts = line.split()
        # g_vram in current firmware (prg32_display_qemu_rgb.c), g_fb before
        if len(parts) == 3 and parts[2] in ("g_vram", "g_fb"):
            return int(parts[0], 16)
    raise SystemExit("g_vram / g_fb not found in the QEMU firmware ELF")


def rgb565_image(raw: bytes) -> Image.Image:
    img = Image.new("RGB", (320, 240))
    px = img.load()
    for i in range(320 * 240):
        v = raw[2 * i] | (raw[2 * i + 1] << 8)
        r, g, b = (v >> 11) & 31, (v >> 5) & 63, v & 31
        px[i % 320, i // 320] = ((r * 527 + 23) >> 6, (g * 259 + 33) >> 6, (b * 527 + 23) >> 6)
    return img


def audio_reader(sock: socket.socket, stop: threading.Event, pcm: bytearray):
    """Grant 20 ms audio credits ('K'), at most one every 20 ms and never more
    than a few ahead of the PCM received, and collect the PCM.

    Credits granted on the wall clock alone pile up in the firmware's UART buffer
    whenever QEMU runs slower than real time (driving, frame grabs); after
    40 to 50 s of that the audio stream stopped. PRG32's own capture tool grants
    one credit per chunk received, as this does, with a small lead."""
    chunk = int(RATE * 0.02) * 2          # one 20 ms credit of 16-bit mono
    ahead = 4
    sent = 0
    sock.settimeout(0.005)
    next_credit = time.monotonic()
    while not stop.is_set():
        now = time.monotonic()
        if now >= next_credit and sent - len(pcm) // chunk < ahead:
            try:
                sock.sendall(b"K")
            except OSError:
                return
            sent += 1
            next_credit += 0.02
            if next_credit < now - 0.2:
                next_credit = now
        try:
            data = sock.recv(8192)
        except (TimeoutError, socket.timeout):
            continue
        except OSError:
            return
        if not data:
            return
        pcm.extend(data)


def console_reader(sock: socket.socket, stop: threading.Event, log: bytearray):
    sock.settimeout(0.3)
    while not stop.is_set():
        try:
            data = sock.recv(4096)
        except (TimeoutError, socket.timeout):
            continue
        except OSError:
            return
        if not data:
            return
        log.extend(data)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cart", type=Path, default=ROOT / "dist/the-nuthacker-qemu.prg32")
    ap.add_argument("--script", choices=sorted(SCRIPTS), default="smoke")
    ap.add_argument("--out", type=Path, default=ROOT / "build/qemu-smoke")
    ap.add_argument("--video", action="store_true", help="record frames for an MP4")
    ap.add_argument("--seconds", type=float, default=30.0, help="length of the MP4")
    ap.add_argument("--fps", type=int, default=8)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    flash_src, efuse_src = PRG32 / "build-qemu/qemu_flash.bin", PRG32 / "build-qemu/qemu_efuse.bin"
    for f in (flash_src, efuse_src, args.cart):
        if not f.exists():
            raise SystemExit(f"missing {f}")

    with tempfile.TemporaryDirectory(prefix="nuthacker-qemu-") as tmp_s:
        tmp = Path(tmp_s)
        flash, efuse = tmp / "flash.bin", tmp / "efuse.bin"
        shutil.copy2(flash_src, flash)
        shutil.copy2(efuse_src, efuse)
        subprocess.run([sys.executable, "-m", "prg32", "qemu", "upload",
                        str(args.cart.resolve()), "--flash", str(flash)], cwd=PRG32, check=True,
                       stdout=subprocess.DEVNULL)
        cmd = [find_qemu(), "-M", "esp32c3", "-m", "4M",
               "-drive", f"file={flash},if=mtd,format=raw",
               "-drive", f"file={efuse},if=none,format=raw,id=efuse",
               "-global", "driver=nvram.esp32c3.efuse,property=drive,value=efuse",
               "-global", "driver=timer.esp32c3.timg,property=wdt_disable,value=true",
               "-nic", "user,model=open_eth", "-display", "sdl",
               "-qmp", f"tcp:127.0.0.1:{QMP_PORT},server=on,wait=off",
               "-serial", f"tcp::{CONSOLE_PORT},server=on,wait=off,nodelay=on",
               "-serial", f"tcp::{AUDIO_PORT},server=on,wait=on,nodelay=on"]
        log = open(tmp / "qemu.log", "wb")
        env = dict(os.environ, SDL_VIDEODRIVER=os.environ.get("SDL_VIDEODRIVER", "offscreen"))
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env)
        stop = threading.Event()
        pcm, transcript = bytearray(), bytearray()
        frames: list[Path] = []
        try:
            audio = connect(AUDIO_PORT, proc)
            threading.Thread(target=audio_reader, args=(audio, stop, pcm), daemon=True).start()
            console = connect(CONSOLE_PORT, proc)
            threading.Thread(target=console_reader, args=(console, stop, transcript), daemon=True).start()
            qmp = Qmp(connect(QMP_PORT, proc))
            fb_addr = framebuffer_address()
            qmp_lock = threading.Lock()

            def grab(path: Path) -> None:
                dump = tmp / "fb.raw"
                with qmp_lock:
                    qmp.execute("stop")
                    # In current firmware g_fb is a pointer to the panel's own
                    # framebuffer, outside the emulated SRAM: follow it.
                    qmp.execute("pmemsave", val=fb_addr, size=4, filename=str(dump))
                    pointer = int.from_bytes(dump.read_bytes(), "little")
                    qmp.execute("pmemsave", val=pointer, size=320 * 240 * 2, filename=str(dump))
                    qmp.execute("cont")
                rgb565_image(dump.read_bytes()).save(path)

            video_stop = threading.Event()
            audio_mark = [0]

            video_done = threading.Event()

            # Frames are taken on the audio clock, not the wall clock. PRG32 QEMU
            # clocks its audio by game frames, so when emulation slows (driving, on
            # a busy host) a wall-clock minute holds less than a minute of sound;
            # frame n is grabbed once n/fps seconds of audio have arrived, so the
            # picture stays on the sound however fast QEMU runs.
            def recorder():
                n, want = 0, int(round(args.seconds * args.fps))
                step = 2 * RATE / args.fps          # bytes of 16-bit mono per frame
                seen, seen_at = len(pcm), time.monotonic()
                try:
                    while not video_stop.is_set() and n < want:
                        if len(pcm) != seen:
                            seen, seen_at = len(pcm), time.monotonic()
                        elif time.monotonic() - seen_at > 10:
                            print(f"warning: no audio for 10 s; video stops at {n} frames", file=sys.stderr)
                            break
                        if len(pcm) - audio_mark[0] < n * step:
                            time.sleep(0.005)
                            continue
                        p = tmp / f"frame{n:05d}.png"
                        grab(p)
                        frames.append(p)
                        n += 1
                except Exception as e:  # never leave a "repeat" waiting for frames that won't come
                    print(f"warning: recorder stopped at frame {n}: {e!r}", file=sys.stderr)
                finally:
                    video_done.set()

            def tap(name: str, seconds: float = 0.12):
                end = time.monotonic() + seconds
                while True:
                    console.sendall(KEYS[name].encode())
                    time.sleep(0.03)
                    if time.monotonic() >= end:
                        break

            rec = None
            steps = list(SCRIPTS[args.script])
            i = 0
            while i < len(steps):
                delay, action, arg = steps[i]
                i += 1
                if action == "repeat":
                    # Repeat the previous `arg` steps until the video is complete.
                    if args.video and rec is not None and not video_done.is_set():
                        i -= arg + 1
                    continue
                if video_done.is_set() and action in ("hold", "chord", "wait"):
                    continue
                time.sleep(delay)
                if args.video and rec is None and action == "rec":
                    audio_mark[0] = len(pcm)
                    rec = threading.Thread(target=recorder, daemon=True)
                    rec.start()
                if action == "key":
                    tap(arg)
                elif action == "hold":
                    tap(arg[0], arg[1])
                elif action == "chord":
                    end = time.monotonic() + arg[1]
                    while time.monotonic() < end:
                        for name in arg[0]:
                            tap(name, 0.0)
                elif action == "shot" and arg:
                    path = args.out / f"{arg}.png"
                    grab(path)
                    print(f"shot {path}")
            if rec is not None:
                video_stop.set()
                rec.join(timeout=5)
        finally:
            stop.set()
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
            log.close()
            (args.out / "console.log").write_bytes(transcript)
            shutil.copy2(tmp / "qemu.log", args.out / "qemu.log")
        if pcm:
            start = audio_mark[0] if args.video else 0
            start -= start % 2            # stay on a 16-bit sample boundary
            data = bytes(pcm[start:])
            data = data[:len(data) - len(data) % 2]
            with wave.open(str(args.out / "audio.wav"), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(RATE)
                w.writeframes(data)
            print(f"audio {args.out / 'audio.wav'} ({len(data) / 2 / RATE:.1f} s)")
        if args.video and frames:
            ffmpeg = shutil.which("ffmpeg") or "ffmpeg"
            for k, f in enumerate(frames):        # the whole panel, firmware bands included
                Image.open(f).resize((640, 480), Image.NEAREST).save(tmp / f"v{k:05d}.png")
            # Frames sit on the audio clock, so the requested rate is the true one.
            fps = args.fps
            seconds = len(frames) / fps
            mp4 = args.out / "preview.mp4"
            subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-framerate", f"{fps:.4f}",
                            "-i", str(tmp / "v%05d.png"), "-i", str(args.out / "audio.wav"),
                            "-t", f"{min(args.seconds, seconds):.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100",
                            "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(mp4)], check=True)
            print(f"video {mp4} ({min(args.seconds, seconds):.1f} s, {len(frames)} frames at {fps:.2f} fps)")
        if b"loaded cartridge" not in transcript.lower() and b"cartridge" not in transcript.lower():
            print("warning: no cartridge load message in console.log", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
