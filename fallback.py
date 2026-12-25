import array
import heapq
import math
import struct

def find_path(grid, start, goal):
    """Алгоритм A* для поиска кратчайшего пути по 2D-сетке (0 - свободно, 1 - стена)."""
    if not grid or not grid[0]:
        return []

    rows, cols = len(grid), len(grid[0])
    start, goal = tuple(start), tuple(goal)

    def heuristic(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    open_set = [(0, start)]
    came_from = {}
    g_score = {start: 0}

    while open_set:
        _, current = heapq.heappop(open_set)
        if current == goal:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.reverse()
            return path

        for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nx, ny = current[0] + dx, current[1] + dy
            neighbor = (nx, ny)
            if 0 <= nx < rows and 0 <= ny < cols and grid[nx][ny] == 0:
                tentative_g = g_score[current] + 1
                if tentative_g < g_score.get(neighbor, 999999):
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    heapq.heappush(open_set, (tentative_g + heuristic(neighbor, goal), neighbor))
    return []

def chase(my_x, my_y, target_x, target_y, speed):
    """Расчёт вектора преследования (dx, dy, dist) к цели."""
    dx = target_x - my_x
    dy = target_y - my_y
    dist = math.hypot(dx, dy)
    if dist == 0:
        return (0.0, 0.0, 0.0)
    return ((dx / dist) * speed, (dy / dist) * speed, dist)

def project_cube(cx, cy, cz, size, rx, ry, rz, screen_w, screen_h, fov=400.0, viewer_dist=5.0):
    """3D-вращение и перспективная проекция всех 12 рёбер куба."""
    ax, ay, az = math.radians(rx), math.radians(ry), math.radians(rz)
    sin_x, cos_x = math.sin(ax), math.cos(ax)
    sin_y, cos_y = math.sin(ay), math.cos(ay)
    sin_z, cos_z = math.sin(az), math.cos(az)

    hs = size * 0.5
    verts = (
        (-hs, -hs, -hs), (hs, -hs, -hs), (hs, hs, -hs), (-hs, hs, -hs),
        (-hs, -hs,  hs), (hs, -hs,  hs), (hs, hs,  hs), (-hs, hs,  hs),
    )
    edges = (
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7),
    )

    proj = []
    for x, y, z in verts:
        y, z = y * cos_x - z * sin_x, y * sin_x + z * cos_x
        x, z = x * cos_y + z * sin_y, -x * sin_y + z * cos_y
        x, y = x * cos_z - y * sin_z, x * sin_z + y * cos_z
        x, y, z = x + cx, y + cy, z + cz

        factor = fov / max(viewer_dist + z, 0.1)
        proj.append((int(x * factor + screen_w * 0.5), int(-y * factor + screen_h * 0.5)))

    return [(proj[a], proj[b]) for a, b in edges]

def make_packet(header_id, payload):
    """Упаковка бинарного пакета с 4-байтным Big-Endian заголовком."""
    data = str(payload).encode("utf-8")
    return struct.pack("!HH", int(header_id), len(data)) + data

def aabb_2d(x1, y1, w1, h1, x2, y2, w2, h2):
    return (x1 < x2 + w2) and (x1 + w1 > x2) and (y1 < y2 + h2) and (y1 + h1 > y2)

def aabb_3d(p1, s1, p2, s2):
    return (
        abs(p1[0] - p2[0]) * 2.0 < (s1[0] + s2[0])
        and abs(p1[1] - p2[1]) * 2.0 < (s1[1] + s2[1])
        and abs(p1[2] - p2[2]) * 2.0 < (s1[2] + s2[2])
    )

def resolve_2d(px, py, pw, ph, bx, by, bw, bh):
    if not aabb_2d(px, py, pw, ph, bx, by, bw, bh):
        return (False, px, py)

    overlap_left = (px + pw) - bx
    overlap_right = (bx + bw) - px
    overlap_top = (py + ph) - by
    overlap_bottom = (by + bh) - py

    min_x = min(overlap_left, overlap_right)
    min_y = min(overlap_top, overlap_bottom)

    if min_x < min_y:
        px += -overlap_left if overlap_left < overlap_right else overlap_right
    else:
        py += -overlap_top if overlap_top < overlap_bottom else overlap_bottom
    return (True, px, py)

def raycast_box(origin, direction, box_pos, box_size):
    tmin, tmax = -1e18, 1e18
    for i in range(3):
        o, d = origin[i], direction[i]
        hs = box_size[i] * 0.5
        bmin, bmax = box_pos[i] - hs, box_pos[i] + hs
        if abs(d) < 1e-9:
            if o < bmin or o > bmax:
                return -1.0
        else:
            inv_d = 1.0 / d
            t1, t2 = (bmin - o) * inv_d, (bmax - o) * inv_d
            if t1 > t2:
                t1, t2 = t2, t1
            tmin = max(tmin, t1)
            tmax = min(tmax, t2)
            if tmin > tmax:
                return -1.0

    if tmax < 0.0:
        return -1.0
    return tmin if tmin >= 0.0 else tmax

def raycast_cubes(origin, direction, cubes_buf, max_dist=100.0):
    hit_idx = -1
    best_dist = max_dist

    if isinstance(cubes_buf, array.array) and cubes_buf.typecode == "d":
        for idx, i in enumerate(range(0, len(cubes_buf), 7)):
            sz = cubes_buf[i + 3]
            d = raycast_box(origin, direction, (cubes_buf[i], cubes_buf[i + 1], cubes_buf[i + 2]), (sz, sz, sz))
            if 0.0 <= d < best_dist:
                best_dist = d
                hit_idx = idx
    else:
        for idx, c in enumerate(cubes_buf):
            sz = c[3]
            d = raycast_box(origin, direction, (c[0], c[1], c[2]), (sz, sz, sz))
            if 0.0 <= d < best_dist:
                best_dist = d
                hit_idx = idx

    return (hit_idx, best_dist if hit_idx != -1 else -1.0)
