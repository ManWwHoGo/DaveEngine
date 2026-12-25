import os
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import ast
import builtins
import datetime
import json
import math
import platform
import random
import re
import socket
import struct
import subprocess
import sys
import threading
import time
from types import SimpleNamespace
import urllib.parse
import webbrowser

from bs4 import BeautifulSoup
import psutil
import pygame
import pyperclip
import requests
import dave_bridge as dave_core

try:
    import winsound
except ImportError:
    winsound = None

try:
    import msvcrt
except ImportError:
    msvcrt = None

ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
STDLIB_DIR = os.path.join(ENGINE_DIR, "libs")

# --- 1. Ввод/вывод и консоль ---
dave_say = lambda *a: print(*a, flush=True)
dave_endl = lambda *a: print(*a, end="\n", flush=True)
dave_input = lambda p="": builtins.input(p)

def dave_clear():
    os.system("cls" if os.name == "nt" else "clear")
    print("\033[H\033[2J", end="", flush=True)

def dave_color(text, color="white"):
    c = {"red": 91, "green": 92, "yellow": 93, "blue": 94, "purple": 95, "cyan": 96, "white": 97}.get(color.lower(), 97)
    print(f"\033[{c}m{text}\033[0m", flush=True)

def dave_flush():
    sys.stdout.flush()
    if msvcrt:
        while msvcrt.kbhit():
            msvcrt.getch()

console_module = SimpleNamespace(
    wait=time.sleep,
    clear=dave_clear,
    color=dave_color,
    flush=dave_flush,
    title=lambda t: os.system(f"title {t}") if os.name == "nt" else None,
)

# --- 2. Система, файлы, время, математика, JSON, железо ---
sys_module = SimpleNamespace(
    run=lambda cmd: subprocess.run(cmd, shell=True),
    open_url=webbrowser.open,
    exit=sys.exit,
    os_name=os.name,
    accelerated=dave_core.IS_CPP,
)

file_module = SimpleNamespace(
    write=lambda p, t: open(p, "w", encoding="utf-8").write(str(t)),
    append=lambda p, t: open(p, "a", encoding="utf-8").write(str(t)),
    read=lambda p: open(p, "r", encoding="utf-8").read(),
    exists=os.path.exists,
    delete=os.remove,
    mkdir=lambda p: os.makedirs(p, exist_ok=True),
    list=os.listdir,
)

time_module = SimpleNamespace(
    now=lambda: datetime.datetime.now().strftime("%H:%M:%S"),
    date=lambda: datetime.datetime.now().strftime("%Y-%m-%d"),
    timestamp=time.time,
    sleep=time.sleep,
)

math_module = SimpleNamespace(
    rand=random.randint,
    choice=random.choice,
    sqrt=math.sqrt,
    sin=math.sin,
    cos=math.cos,
    round=round,
    abs=abs,
    min=min,
    max=max,
    pi=math.pi,
)

json_module = SimpleNamespace(
    parse=json.loads,
    stringify=lambda o: json.dumps(o, ensure_ascii=False, indent=2),
)

def device_info():
    ram, bat = psutil.virtual_memory(), psutil.sensors_battery()
    return SimpleNamespace(
        os=f"{platform.system()} {platform.release()}",
        cpu=platform.processor(),
        cpu_cores=psutil.cpu_count(True),
        cpu_load=psutil.cpu_percent(0.2),
        ram_total_gb=round(ram.total / (1024**3), 1),
        ram_used_percent=ram.percent,
        battery=bat.percent if bat else 100,
    )

device_module = SimpleNamespace(
    info=device_info,
    drives=lambda: [p.device for p in psutil.disk_partitions()],
    copy=pyperclip.copy,
    paste=pyperclip.paste,
)

# --- 3. Сеть и парсинг ---
def net_get(url):
    r = requests.get(url, headers={"User-Agent": "DaveEngine/2.1"}, timeout=10)
    r.encoding = "utf-8"
    return r.text

def net_post(url, data):
    r = requests.post(url, json=data, timeout=15)
    r.encoding = "utf-8"
    return r.text

def net_get_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()

def net_check_port(host, port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.5)
        return s.connect_ex((host, int(port))) == 0

def net_download(url, path):
    r = requests.get(url, headers={"User-Agent": "DaveEngine/2.1"}, timeout=20)
    open(path, "wb").write(r.content)
    return True

def net_make_packet(hid, text):
    return dave_core.make_packet(int(hid), str(text))

def net_unpack_packet(pkt):
    hid, length = struct.unpack("!HH", pkt[:4])
    return SimpleNamespace(id=hid, length=length, data=pkt[4 : 4 + length].decode("utf-8", "replace"))

def net_send_udp(ip, port, pkt):
    data = pkt.encode("utf-8") if isinstance(pkt, str) else pkt
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.sendto(data, (ip, int(port)))

def net_listen_udp(port, timeout=5):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(timeout)
        try:
            s.bind(("0.0.0.0", int(port)))
            data, addr = s.recvfrom(4096)
            return SimpleNamespace(data=data, ip=addr[0], port=addr[1])
        except socket.timeout:
            return None

net_module = SimpleNamespace(
    get=net_get,
    post=net_post,
    encode=urllib.parse.quote,
    get_ip=net_get_ip,
    public_ip=lambda: requests.get("https://ipify.org", timeout=5).text,
    check_port=net_check_port,
    download=net_download,
    make_packet=net_make_packet,
    unpack_packet=net_unpack_packet,
    send_udp=net_send_udp,
    listen_udp=net_listen_udp,
)

parse_module = SimpleNamespace(
    select=lambda html, css: [e.get_text(strip=True) for e in BeautifulSoup(html, "html.parser").select(css)],
    links=lambda html: [a["href"] for a in BeautifulSoup(html, "html.parser").find_all("a", href=True)],
    regex=lambda txt, pat: re.findall(pat, txt),
)

# --- 4. Графика (2D), мышь и звук ---
_gfx_screen, _gfx_clock, _audio_inited = None, None, False
_COLORS = {
    "red": (235, 64, 52), "green": (46, 204, 113), "blue": (52, 152, 219),
    "yellow": (241, 196, 15), "purple": (155, 89, 182), "cyan": (26, 188, 156),
    "orange": (230, 126, 34), "white": (245, 245, 245), "black": (15, 15, 20), "gray": (127, 140, 141),
}
_PALETTE = {k[0].upper() if k != "black" else "K": v for k, v in _COLORS.items()}
_PALETTE["S"] = _COLORS["gray"]

_col = lambda c: tuple(c) if isinstance(c, (tuple, list)) else _COLORS.get(str(c).lower(), (255, 255, 255))

def gfx_init(w=800, h=600, title="Dave Engine"):
    global _gfx_screen, _gfx_clock
    pygame.init()
    _gfx_screen = pygame.display.set_mode((int(w), int(h)), 0, 32)
    pygame.display.set_caption(str(title))
    _gfx_clock = pygame.time.Clock()

def gfx_loop(fps=60):
    if any(e.type == pygame.QUIT for e in pygame.event.get()):
        pygame.quit()
        return False
    pygame.display.flip()
    if _gfx_clock:
        _gfx_clock.tick(int(fps))
    return True

def gfx_fill(c="black"):
    if _gfx_screen:
        _gfx_screen.fill(_col(c))
        dave_core.clear_zbuf(_gfx_screen)

def gfx_mouse():
    mx, my = pygame.mouse.get_pos()
    dx, dy = pygame.mouse.get_rel()
    btns = pygame.mouse.get_pressed()
    return SimpleNamespace(
        x=mx, y=my, dx=dx, dy=dy,
        click=btns[0], left=btns[0], middle=btns[1], right=btns[2],
    )

def gfx_mouse_lock(locked=True):
    pygame.mouse.set_visible(not locked)
    pygame.event.set_grab(bool(locked))
    pygame.mouse.get_rel()

def gfx_text_sprite(art, px=8):
    lines = [l.strip() for l in art.strip().splitlines() if l.strip()]
    if not lines:
        return None
    surf = pygame.Surface((max(map(len, lines)) * px, len(lines) * px), pygame.SRCALPHA)
    for r, line in enumerate(lines):
        for c, ch in enumerate(line):
            if ch in _PALETTE:
                pygame.draw.rect(surf, _PALETTE[ch], (c * px, r * px, px, px))
    return surf

def gfx_load_sprite(path, w=None, h=None, trans=True):
    s = pygame.image.load(path)
    if _gfx_screen:
        s = s.convert()
        if trans:
            s.set_colorkey(s.get_at((0, 0)))
            s = s.convert_alpha()
    return pygame.transform.smoothscale(s, (int(w), int(h))) if w and h else s

def gfx_key(k):
    keys, k = pygame.key.get_pressed(), str(k).upper()
    sp = {
        "SPACE": pygame.K_SPACE, "LEFT": pygame.K_LEFT, "RIGHT": pygame.K_RIGHT,
        "UP": pygame.K_UP, "DOWN": pygame.K_DOWN, "ESC": pygame.K_ESCAPE, "ENTER": pygame.K_RETURN,
    }
    code = sp.get(k) or getattr(pygame, f"K_{k.lower()}", None)
    return bool(code and keys[code])

gfx_module = SimpleNamespace(
    init=gfx_init,
    loop=gfx_loop,
    fill=gfx_fill,
    rgb=lambda r, g, b: (int(r), int(g), int(b)),
    rect=lambda x, y, w, h, c="white": pygame.draw.rect(_gfx_screen, _col(c), (int(x), int(y), int(w), int(h))) if _gfx_screen else None,
    circle=lambda x, y, r, c="white": pygame.draw.circle(_gfx_screen, _col(c), (int(x), int(y)), int(r)) if _gfx_screen else None,
    line=lambda x1, y1, x2, y2, c="white", w=2: pygame.draw.line(_gfx_screen, _col(c), (int(x1), int(y1)), (int(x2), int(y2)), int(w)) if _gfx_screen else None,
    text=lambda t, x, y, s=24, c="white": _gfx_screen.blit(pygame.font.SysFont("consolas", int(s), bold=True).render(str(t), True, _col(c)), (int(x), int(y))) if _gfx_screen else None,
    mouse=gfx_mouse,
    mouse_lock=gfx_mouse_lock,
    text_sprite=gfx_text_sprite,
    load_sprite=gfx_load_sprite,
    key=gfx_key,
    draw=lambda s, x, y: _gfx_screen.blit(s, (int(x), int(y))) if _gfx_screen and s else None,
)

def audio_play(path, vol=1.0):
    global _audio_inited
    if not _audio_inited:
        pygame.mixer.init()
        _audio_inited = True
    s = pygame.mixer.Sound(path)
    s.set_volume(float(vol))
    s.play()

audio_module = SimpleNamespace(
    play=audio_play,
    beep=lambda f=440, ms=150: threading.Thread(target=winsound.Beep, args=(int(f), int(ms)), daemon=True).start() if winsound else None,
)

# --- 5. C++ ускоренные модули (bot, gfx3d, phys) ---
def bot_chase(mx, my, tx, ty, sp):
    dx, dy, dist = dave_core.chase(mx, my, tx, ty, sp)
    return SimpleNamespace(dx=dx, dy=dy, dist=dist)

bot_module = SimpleNamespace(
    update_map=dave_core.update_map,
    find_path=lambda grid, st, gl: [list(p) for p in dave_core.find_path(grid, tuple(st), tuple(gl))],
    chase=bot_chase,
    best_move=lambda d: max(d, key=d.get) if d else None,
)

def _proj(p, fov=400, vd=5):
    w, h = _gfx_screen.get_size()
    f = fov / max(vd + p[2], 0.1)
    return (int(p[0] * f + w / 2), int(-p[1] * f + h / 2))

def gfx3d_set_cube(buf, idx, cx, cy, cz, size=1.0, rx=0, ry=0, rz=0):
    i = int(idx) * 7
    buf[i] = cx
    buf[i + 1] = cy
    buf[i + 2] = cz
    buf[i + 3] = size
    buf[i + 4] = rx
    buf[i + 5] = ry
    buf[i + 6] = rz

def gfx3d_camera_dir():
    dx, dy, dz = dave_core.get_camera_dir()
    return SimpleNamespace(dx=dx, dy=dy, dz=dz)

gfx3d_module = SimpleNamespace(
    line=lambda p1, p2, c="white", w=2: pygame.draw.line(_gfx_screen, _col(c), _proj(p1), _proj(p2), int(w)) if _gfx_screen else None,
    cube=lambda cx, cy, cz, size=1.0, rx=0, ry=0, rz=0, color="cyan": dave_core.render_cube(_gfx_screen, cx, cy, cz, size, rx, ry, rz, _col(color)) if _gfx_screen else None,
    cubes=lambda buf, color="cyan": dave_core.render_cubes_batch(_gfx_screen, buf, _col(color)) if _gfx_screen else None,
    solid_cube=lambda cx, cy, cz, size=1.0, rx=0, ry=0, rz=0, color="cyan": dave_core.render_solid_cube(_gfx_screen, cx, cy, cz, size, rx, ry, rz, _col(color)) if _gfx_screen else None,
    solid_cubes=lambda buf, color="cyan": dave_core.render_solid_cubes_batch(_gfx_screen, buf, _col(color)) if _gfx_screen else None,
    floor=lambda size=10, step=1, y=-1.5, color="gray": dave_core.render_floor(_gfx_screen, size, step, y, _col(color)) if _gfx_screen else None,
    buffer=dave_core.create_cube_buffer,
    set_cube=gfx3d_set_cube,
    camera=dave_core.set_camera,
    camera_dir=gfx3d_camera_dir,
)

def phys_resolve_2d(px, py, pw, ph, bx, by, bw, bh):
    hit, nx, ny = dave_core.resolve_2d(px, py, pw, ph, bx, by, bw, bh)
    return SimpleNamespace(hit=hit, x=nx, y=ny)

def phys_raycast_cubes(origin, direction, buf, max_dist=100.0):
    idx, dist = dave_core.raycast_cubes(origin, direction, buf, max_dist)
    return SimpleNamespace(hit=(idx != -1), index=idx, dist=dist)

phys_module = SimpleNamespace(
    aabb2d=dave_core.aabb_2d,
    aabb3d=dave_core.aabb_3d,
    resolve2d=phys_resolve_2d,
    raycast_box=dave_core.raycast_box,
    raycast_cubes=phys_raycast_cubes,
)

# --- 6. Транспилятор языка Dave (fus, { }, типы) и запуск ---
_loaded = {}

def _transpile_dave(code):
    parts = re.split(r'("""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')', code)
    out = []
    indent = 0
    uses_braces = "{" in code and "}" in code

    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            out.append(part)
            continue

        part = re.sub(r"\bfus\b", "def", part)
        part = re.sub(r"\bforever\b", "while True", part)
        part = re.sub(r"\b(int|str|float|bool|var)\s+", "", part)

        if not uses_braces:
            out.append(part)
            continue

        lines = part.splitlines(keepends=True)
        converted = []
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                converted.append(line)
                continue

            while stripped.startswith("}"):
                indent = max(0, indent - 1)
                stripped = stripped[1:].strip()

            if not stripped:
                continue

            if stripped.endswith("{"):
                header = stripped[:-1].rstrip()
                if not header.endswith(":"):
                    header += ":"
                converted.append(("    " * indent) + header + "\n")
                indent += 1
            else:
                converted.append(("    " * indent) + stripped + "\n")
        out.append("".join(converted))

    return "".join(out)

def compile_dave(code, fn):
    py_code = _transpile_dave(code)
    tree = ast.parse(py_code, filename=fn)
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute) and n.attr.startswith("__"):
            raise PermissionError(f"Доступ к '{n.attr}' запрещён")
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            raise PermissionError("Используйте use('имя_файла')")
    return compile(tree, fn, "exec")

def dave_use(name):
    fn = name if name.endswith(".dave") else f"{name}.dave"
    path = next((p for p in (os.path.abspath(fn), os.path.abspath(os.path.join(STDLIB_DIR, fn))) if os.path.exists(p)), None)
    if not path:
        raise FileNotFoundError(f"Модуль '{fn}' не найден")
    if path in _loaded:
        return _loaded[path]
    env = stdlib.copy()
    with open(path, encoding="utf-8") as f:
        exec(compile_dave(f.read(), path), env)
    _loaded[path] = SimpleNamespace(**{k: v for k, v in env.items() if k not in stdlib})
    return _loaded[path]

stdlib = {
    "__builtins__": {},
    "say": dave_say, "endl": dave_endl, "input": dave_input, "use": dave_use,
    "int": int, "str": str, "float": float, "bool": bool,
    "len": len, "range": range, "list": list, "dict": dict,
    "console": console_module, "sys": sys_module, "file": file_module,
    "time": time_module, "math": math_module, "net": net_module,
    "parse": parse_module, "device": device_module, "json": json_module,
    "gfx": gfx_module, "audio": audio_module, "bot": bot_module,
    "gfx3d": gfx3d_module, "phys": phys_module,
}

def execute_file(fn):
    try:
        with open(fn, encoding="utf-8") as f:
            exec(compile_dave(f.read(), fn), stdlib.copy())
    except SyntaxError as e:
        print(f"[SYNTAX ERROR] {fn}, строка {e.lineno}: {e.text.strip() if e.text else ''}")
    except Exception as e:
        print(f"[RUNTIME ERROR] {e}")

def register_extension():
    import winreg
    os.makedirs(STDLIB_DIR, exist_ok=True)
    cmd = f'"{os.path.abspath(sys.executable)}" "{os.path.abspath(__file__)}" "%1"'
    entries = [
        (r"Software\Classes\.dave", "DaveScriptFile"),
        (r"Software\Classes\DaveScriptFile", "Dave Language Script"),
        (r"Software\Classes\DaveScriptFile\shell\open\command", cmd),
    ]
    for sub, val in entries:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, sub) as k:
            winreg.SetValue(k, "", winreg.REG_SZ, val)
    print("[SYSTEM] Формат .dave и папка libs настроены!")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "--install":
            register_extension()
        else:
            target = os.path.abspath(sys.argv[1])
            os.chdir(os.path.dirname(target))
            execute_file(target)
            builtins.input("\n[Нажмите Enter для выхода...]")
    else:
        execute_file("nuke.dave")
