"""Socket-activated takeover sensor. Never transmit key codes or pointer coordinates."""
import os
import select
import socket
import struct
import time
from pathlib import Path

EVENT = struct.Struct('@llHHi')
FLAGS = {'KEYBOARD', 'KEY', 'MOUSE', 'TOUCHPAD', 'TOUCHSCREEN', 'TABLET', 'POINTINGSTICK'}


def devices():
    paths = {}
    flags = set()
    for path in Path('/dev/input').glob('event[0-9]*'):
        st = path.stat()
        props = Path(f'/run/udev/data/c{os.major(st.st_rdev)}:{os.minor(st.st_rdev)}').read_text().splitlines()
        kinds = {k for k in FLAGS if f'E:ID_INPUT_{k}=1' in props}
        if kinds:
            paths[path] = st.st_ino
            flags.update(kinds)
    if 'KEYBOARD' not in flags or not flags.intersection({'MOUSE','TOUCHPAD','POINTINGSTICK'}):
        raise RuntimeError('Keyboard and pointer required')
    return paths


def signal(data):
    activity = False
    escape = False
    for _, _, kind, code, value in EVENT.iter_unpack(data):
        if kind == 0 and code == 3:
            raise RuntimeError('Dropped events')
        if kind == 1 and code == 1 and value == 1:
            escape = True
        elif (kind == 1 and value) or kind in (2, 3):
            activity = True
    return b'E' if escape else b'A' if activity else b''


def serve():
    sock = socket.socket(fileno=0)
    _, uid, _ = struct.unpack('3i',sock.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
    sock.settimeout(.2)
    inventory = devices()
    fds = [os.open(p, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC | os.O_NOFOLLOW) for p in inventory]
    check = beat = 0
    while True:
        now = time.monotonic()
        if now >= check:
            if devices() != inventory:
                return  # reconnect to establish coverage after hotplug
            check = now + .25
        if now >= beat:
            if f'ACTIVE_UID={uid}' not in Path('/run/systemd/seats/seat0').read_text().splitlines():
                return
            sock.sendall(b'H')
            beat = now + .05
        ready, _, _ = select.select([sock,*fds],[],[],max(0,beat-time.monotonic()))
        if sock in ready:
            return
        for fd in ready:
            data = os.read(fd, EVENT.size*64)
            if not data:
                return
            msg = signal(data)
            if msg:
                sock.sendall(msg)


if __name__ == '__main__':
    serve()
