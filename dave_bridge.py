import array
import ctypes
import os
import pygame

_dll_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dave_core.dll")

def _pack_color(surface, rgb):
    return surface.map_rgb(rgb) & 0xFFFFFFFF

if os.path.exists(_dll_path):
    _lib = ctypes.CDLL(_dll_path)

    # --- 1. Поиск пути A* ---
    _lib.cpp_set_map.argtypes = [ctypes.POINTER(ctypes.c_int), ctypes.c_int, ctypes.c_int]
    _lib.cpp_find_path_fast.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_int), ctypes.c_int,
    ]
    _lib.cpp_find_path_fast.restype = ctypes.c_int

    # --- 2. Вектор преследования ---
    _lib.cpp_chase.argtypes = [
        ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
        ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double),
    ]

    # --- 3. Проволочный 3D софт-рендерер ---
    _lib.cpp_render_cube.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_double, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
        ctypes.c_uint32, ctypes.c_double, ctypes.c_double,
    ]

    _lib.cpp_render_cubes_batch.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_double), ctypes.c_int,
        ctypes.c_uint32, ctypes.c_double, ctypes.c_double,
    ]

    _lib.cpp_render_floor.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, ctypes.c_double,
        ctypes.c_uint32, ctypes.c_double, ctypes.c_double,
    ]

    # --- 4. 3D-камера, Z-буфер и твёрдые кубы ---
    _lib.cpp_clear_zbuf.argtypes = [ctypes.c_int, ctypes.c_int]
    _lib.cpp_set_camera.argtypes = [ctypes.c_double] * 5
    _lib.cpp_get_camera_dir.argtypes = [ctypes.POINTER(ctypes.c_double)] * 3

    _lib.cpp_render_solid_cube.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_double, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
        ctypes.c_uint32, ctypes.c_double,
    ]

    _lib.cpp_render_solid_cubes_batch.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_double), ctypes.c_int,
        ctypes.c_uint32, ctypes.c_double,
    ]

    # --- 5. Сборка пакетов ---
    _lib.cpp_make_packet.argtypes = [
        ctypes.c_uint16, ctypes.c_char_p, ctypes.c_uint16, ctypes.POINTER(ctypes.c_uint8)
    ]
    _lib.cpp_make_packet.restype = ctypes.c_int

    # --- 6. Физика и рейкаст ---
    _lib.cpp_aabb_2d.argtypes = [ctypes.c_double] * 8
    _lib.cpp_aabb_2d.restype = ctypes.c_int

    _lib.cpp_aabb_3d.argtypes = [ctypes.c_double] * 12
    _lib.cpp_aabb_3d.restype = ctypes.c_int

    _lib.cpp_resolve_2d.argtypes = [
        ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double),
        ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
    ]
    _lib.cpp_resolve_2d.restype = ctypes.c_int

    _lib.cpp_raycast_box.argtypes = [ctypes.c_double] * 12
    _lib.cpp_raycast_box.restype = ctypes.c_double

    _lib.cpp_raycast_cubes_batch.argtypes = [
        ctypes.c_double, ctypes.c_double, ctypes.c_double,
        ctypes.c_double, ctypes.c_double, ctypes.c_double,
        ctypes.POINTER(ctypes.c_double), ctypes.c_int,
        ctypes.c_double, ctypes.POINTER(ctypes.c_double),
    ]
    _lib.cpp_raycast_cubes_batch.restype = ctypes.c_int

    IS_CPP = True
    _cached_grid_id = None
    _cached_max_steps = 0
    _cached_out_buf = None
    _batch_buf = array.array("d")

    def _to_buf(cubes):
        if isinstance(cubes, array.array) and cubes.typecode == "d":
            return cubes, len(cubes) // 7
        n = len(cubes)
        need = n * 7
        if len(_batch_buf) < need:
            _batch_buf.extend([0.0] * (need - len(_batch_buf)))
        idx = 0
        for cx, cy, cz, size, rx, ry, rz in cubes:
            _batch_buf[idx] = cx
            _batch_buf[idx + 1] = cy
            _batch_buf[idx + 2] = cz
            _batch_buf[idx + 3] = size
            _batch_buf[idx + 4] = rx
            _batch_buf[idx + 5] = ry
            _batch_buf[idx + 6] = rz
            idx += 7
        return _batch_buf, n

    def create_cube_buffer(count):
        return array.array("d", [0.0] * (int(count) * 7))

    def update_map(grid):
        global _cached_grid_id, _cached_max_steps, _cached_out_buf
        rows, cols = len(grid), len(grid[0])
        flat = [cell for row in grid for cell in row]
        _lib.cpp_set_map((ctypes.c_int * len(flat))(*flat), rows, cols)
        _cached_grid_id = id(grid)
        _cached_max_steps = rows * cols
        _cached_out_buf = (ctypes.c_int * (_cached_max_steps * 2))()

    def find_path(grid, start, goal):
        if id(grid) != _cached_grid_id:
            update_map(grid)
        n = _lib.cpp_find_path_fast(
            start[0], start[1], goal[0], goal[1], _cached_out_buf, _cached_max_steps
        )
        return [(_cached_out_buf[i * 2], _cached_out_buf[i * 2 + 1]) for i in range(n)]

    def chase(my_x, my_y, target_x, target_y, speed):
        dx, dy, dist = ctypes.c_double(), ctypes.c_double(), ctypes.c_double()
        _lib.cpp_chase(my_x, my_y, target_x, target_y, speed, ctypes.byref(dx), ctypes.byref(dy), ctypes.byref(dist))
        return (dx.value, dy.value, dist.value)

    def clear_zbuf(surface):
        w, h = surface.get_size()
        _lib.cpp_clear_zbuf(w, h)

    def set_camera(x, y, z, yaw, pitch):
        _lib.cpp_set_camera(x, y, z, yaw, pitch)

    def get_camera_dir():
        dx, dy, dz = ctypes.c_double(), ctypes.c_double(), ctypes.c_double()
        _lib.cpp_get_camera_dir(ctypes.byref(dx), ctypes.byref(dy), ctypes.byref(dz))
        return (dx.value, dy.value, dz.value)

    def render_cube(surface, cx, cy, cz, size, rx, ry, rz, rgb, fov=400.0, viewer_dist=5.0):
        w, h = surface.get_size()
        col = _pack_color(surface, rgb)
        surface.lock()
        try:
            _lib.cpp_render_cube(
                surface._pixels_address, surface.get_pitch(), w, h,
                cx, cy, cz, size, rx, ry, rz, col, fov, viewer_dist
            )
        finally:
            surface.unlock()

    def render_cubes_batch(surface, cubes, rgb, fov=400.0, viewer_dist=5.0):
        buf, n = _to_buf(cubes)
        if n == 0:
            return
        w, h = surface.get_size()
        col = _pack_color(surface, rgb)
        ptr = ctypes.cast(buf.buffer_info()[0], ctypes.POINTER(ctypes.c_double))
        surface.lock()
        try:
            _lib.cpp_render_cubes_batch(
                surface._pixels_address, surface.get_pitch(), w, h,
                ptr, n, col, fov, viewer_dist
            )
        finally:
            surface.unlock()

    def render_solid_cube(surface, cx, cy, cz, size, rx, ry, rz, rgb, fov=400.0):
        w, h = surface.get_size()
        col = _pack_color(surface, rgb)
        surface.lock()
        try:
            _lib.cpp_render_solid_cube(
                surface._pixels_address, surface.get_pitch(), w, h,
                cx, cy, cz, size, rx, ry, rz, col, fov
            )
        finally:
            surface.unlock()

    def render_solid_cubes_batch(surface, cubes, rgb, fov=400.0):
        buf, n = _to_buf(cubes)
        if n == 0:
            return
        w, h = surface.get_size()
        col = _pack_color(surface, rgb)
        ptr = ctypes.cast(buf.buffer_info()[0], ctypes.POINTER(ctypes.c_double))
        surface.lock()
        try:
            _lib.cpp_render_solid_cubes_batch(
                surface._pixels_address, surface.get_pitch(), w, h,
                ptr, n, col, fov
            )
        finally:
            surface.unlock()

    def render_floor(surface, size, step, y_pos, rgb, fov=400.0, viewer_dist=5.0):
        w, h = surface.get_size()
        col = _pack_color(surface, rgb)
        surface.lock()
        try:
            _lib.cpp_render_floor(
                surface._pixels_address, surface.get_pitch(), w, h,
                int(size), int(step), float(y_pos), col, fov, viewer_dist
            )
        finally:
            surface.unlock()

    def make_packet(header_id, payload):
        raw = str(payload).encode("utf-8")
        c_buf = (ctypes.c_uint8 * (4 + len(raw)))()
        total = _lib.cpp_make_packet(int(header_id), raw, len(raw), c_buf)
        return bytes(c_buf[:total])

    def aabb_2d(x1, y1, w1, h1, x2, y2, w2, h2):
        return bool(_lib.cpp_aabb_2d(x1, y1, w1, h1, x2, y2, w2, h2))

    def aabb_3d(p1, s1, p2, s2):
        return bool(_lib.cpp_aabb_3d(
            p1[0], p1[1], p1[2], s1[0], s1[1], s1[2],
            p2[0], p2[1], p2[2], s2[0], s2[1], s2[2]
        ))

    def resolve_2d(px, py, pw, ph, bx, by, bw, bh):
        cx, cy = ctypes.c_double(px), ctypes.c_double(py)
        hit = bool(_lib.cpp_resolve_2d(ctypes.byref(cx), ctypes.byref(cy), pw, ph, bx, by, bw, bh))
        return (hit, cx.value, cy.value)

    def raycast_box(origin, direction, box_pos, box_size):
        return _lib.cpp_raycast_box(
            origin[0], origin[1], origin[2],
            direction[0], direction[1], direction[2],
            box_pos[0], box_pos[1], box_pos[2],
            box_size[0], box_size[1], box_size[2]
        )

    def raycast_cubes(origin, direction, cubes_buf, max_dist=100.0):
        buf, n = _to_buf(cubes_buf)
        if n == 0:
            return (-1, -1.0)
        ptr = ctypes.cast(buf.buffer_info()[0], ctypes.POINTER(ctypes.c_double))
        dist = ctypes.c_double(-1.0)
        idx = _lib.cpp_raycast_cubes_batch(
            origin[0], origin[1], origin[2],
            direction[0], direction[1], direction[2],
            ptr, n, max_dist, ctypes.byref(dist)
        )
        return (idx, dist.value)
else:
    import math
    from fallback import (
        find_path, chase, project_cube, make_packet,
        aabb_2d, aabb_3d, resolve_2d, raycast_box, raycast_cubes,
    )
    IS_CPP = False
    _fb_cam = [0.0, 0.0, -5.0, 0.0, 0.0]

    def create_cube_buffer(count):
        return array.array("d", [0.0] * (int(count) * 7))

    def update_map(grid):
        pass

    def clear_zbuf(surface):
        pass

    def set_camera(x, y, z, yaw, pitch):
        _fb_cam[:] = [x, y, z, yaw, pitch]

    def get_camera_dir():
        ry, rp = math.radians(_fb_cam[3]), math.radians(_fb_cam[4])
        return (math.sin(ry) * math.cos(rp), -math.sin(rp), math.cos(ry) * math.cos(rp))

    def render_cube(surface, cx, cy, cz, size, rx, ry, rz, rgb, fov=400.0, viewer_dist=5.0):
        w, h = surface.get_size()
        for p1, p2 in project_cube(cx, cy, cz, size, rx, ry, rz, w, h, fov, viewer_dist):
            pygame.draw.line(surface, rgb, p1, p2, 2)

    def render_cubes_batch(surface, cubes, rgb, fov=400.0, viewer_dist=5.0):
        if isinstance(cubes, array.array) and cubes.typecode == "d":
            for i in range(0, len(cubes), 7):
                render_cube(surface, cubes[i], cubes[i + 1], cubes[i + 2], cubes[i + 3], cubes[i + 4], cubes[i + 5], cubes[i + 6], rgb, fov, viewer_dist)
        else:
            for c in cubes:
                render_cube(surface, c[0], c[1], c[2], c[3], c[4], c[5], c[6], rgb, fov, viewer_dist)

    render_solid_cube = render_cube
    render_solid_cubes_batch = render_cubes_batch

    def render_floor(surface, size, step, y_pos, rgb, fov=400.0, viewer_dist=5.0):
        w, h = surface.get_size()

        def proj(x, y, z):
            f = fov / max(viewer_dist + z, 0.1)
            return (int(x * f + w / 2), int(-y * f + h / 2))

        for i in range(-size, size + 1, step):
            pygame.draw.line(surface, rgb, proj(i, y_pos, -size), proj(i, y_pos, size), 1)
            pygame.draw.line(surface, rgb, proj(-size, y_pos, i), proj(size, y_pos, i), 1)
