#include <vector>
#include <queue>
#include <cmath>
#include <cstring>
#include <cstdint>
#include <algorithm>

#ifdef _WIN32
  #define EXPORT extern "C" __declspec(dllexport)
#else
  #define EXPORT extern "C"
#endif

// --- 1. Кэшированный A* поиск пути ---
static std::vector<int> g_map;
static int g_rows = 0;
static int g_cols = 0;
static std::vector<int> g_score_buf;
static std::vector<int> g_came_from_buf;
static std::vector<int> g_gen_buf;
static int g_search_id = 0;

EXPORT void cpp_set_map(const int* grid, int rows, int cols) {
    g_rows = rows;
    g_cols = cols;
    int total = rows * cols;
    g_map.assign(grid, grid + total);
    g_score_buf.assign(total, 0);
    g_came_from_buf.assign(total, -1);
    g_gen_buf.assign(total, 0);
    g_search_id = 0;
}

EXPORT int cpp_find_path_fast(
    int start_x, int start_y, int goal_x, int goal_y,
    int* out_path, int max_steps
) {
    if (g_rows <= 0 || g_cols <= 0) return 0;
    int cols = g_cols, rows = g_rows;
    int start_idx = start_x * cols + start_y;
    int goal_idx = goal_x * cols + goal_y;

    if (start_idx < 0 || start_idx >= rows * cols || goal_idx < 0 || goal_idx >= rows * cols) return 0;
    if (g_map[goal_idx] != 0) return 0;

    int sid = ++g_search_id;
    auto heuristic = [](int r1, int c1, int r2, int c2) {
        return std::abs(r1 - r2) + std::abs(c1 - c2);
    };

    using Node = std::pair<int, int>;
    std::priority_queue<Node, std::vector<Node>, std::greater<Node>> open_set;

    g_gen_buf[start_idx] = sid;
    g_score_buf[start_idx] = 0;
    g_came_from_buf[start_idx] = -1;
    open_set.emplace(heuristic(start_x, start_y, goal_x, goal_y), start_idx);

    const int dirs[4][2] = {{0, 1}, {0, -1}, {1, 0}, {-1, 0}};

    while (!open_set.empty()) {
        int current = open_set.top().second;
        open_set.pop();

        if (current == goal_idx) {
            int count = 0, cur = current;
            while (cur != start_idx && cur != -1 && count < max_steps) {
                out_path[count * 2] = cur / cols;
                out_path[count * 2 + 1] = cur % cols;
                cur = g_came_from_buf[cur];
                count++;
            }
            for (int i = 0; i < count / 2; ++i) {
                std::swap(out_path[i * 2], out_path[(count - 1 - i) * 2]);
                std::swap(out_path[i * 2 + 1], out_path[(count - 1 - i) * 2 + 1]);
            }
            return count;
        }

        int cx = current / cols, cy = current % cols;
        int next_g = g_score_buf[current] + 1;

        for (auto& d : dirs) {
            int nx = cx + d[0], ny = cy + d[1];
            if (nx >= 0 && nx < rows && ny >= 0 && ny < cols) {
                int n_idx = nx * cols + ny;
                if (g_map[n_idx] == 0) {
                    if (g_gen_buf[n_idx] != sid || next_g < g_score_buf[n_idx]) {
                        g_gen_buf[n_idx] = sid;
                        g_came_from_buf[n_idx] = current;
                        g_score_buf[n_idx] = next_g;
                        open_set.emplace(next_g + heuristic(nx, ny, goal_x, goal_y), n_idx);
                    }
                }
            }
        }
    }
    return 0;
}

// --- 2. Вектор преследования ---
EXPORT void cpp_chase(
    double my_x, double my_y, double target_x, double target_y, double speed,
    double* out_dx, double* out_dy, double* out_dist
) {
    double dx = target_x - my_x, dy = target_y - my_y;
    double dist = std::hypot(dx, dy);
    if (dist == 0.0) {
        *out_dx = 0.0; *out_dy = 0.0; *out_dist = 0.0;
    } else {
        *out_dx = (dx / dist) * speed;
        *out_dy = (dy / dist) * speed;
        *out_dist = dist;
    }
}

// --- 3. Прямой 3D-рендерер в буфер экрана (алгоритм Брезенхэма + проекция) ---
static inline void DrawLineBuffer(uint8_t* buf, int pitch, int w, int h, int x0, int y0, int x1, int y1, uint32_t color) {
    // Быстрое отсечение отрезков полностью за пределами экрана
    if ((x0 < 0 && x1 < 0) || (x0 >= w && x1 >= w) || (y0 < 0 && y1 < 0) || (y0 >= h && y1 >= h)) return;

    int dx = std::abs(x1 - x0), sx = x0 < x1 ? 1 : -1;
    int dy = -std::abs(y1 - y0), sy = y0 < y1 ? 1 : -1;
    int err = dx + dy;

    while (true) {
        if ((unsigned)x0 < (unsigned)w && (unsigned)y0 < (unsigned)h) {
            *(uint32_t*)(buf + y0 * pitch + x0 * 4) = color;
        }
        if (x0 == x1 && y0 == y1) break;
        int e2 = 2 * err;
        if (e2 >= dy) { err += dy; x0 += sx; }
        if (e2 <= dx) { err += dx; y0 += sy; }
    }
}

// Рендер одного 3D-куба прямо в буфер pygame
EXPORT void cpp_render_cube(
    uint8_t* pixels, int pitch, int w, int h,
    double cx, double cy, double cz,
    double size, double rx, double ry, double rz,
    uint32_t color, double fov, double viewer_dist
) {
    const double PI = 3.14159265358979323846;
    double ax = rx * PI / 180.0, ay = ry * PI / 180.0, az = rz * PI / 180.0;
    double sinX = std::sin(ax), cosX = std::cos(ax);
    double sinY = std::sin(ay), cosY = std::cos(ay);
    double sinZ = std::sin(az), cosZ = std::cos(az);

    double hs = size * 0.5;
    double verts[8][3] = {
        {-hs, -hs, -hs}, {hs, -hs, -hs}, {hs, hs, -hs}, {-hs, hs, -hs},
        {-hs, -hs,  hs}, {hs, -hs,  hs}, {hs, hs,  hs}, {-hs, hs,  hs}
    };

    int proj[8][2];
    double half_w = w * 0.5, half_h = h * 0.5;

    for (int i = 0; i < 8; ++i) {
        double x = verts[i][0], y = verts[i][1], z = verts[i][2];

        double y1 = y * cosX - z * sinX, z1 = y * sinX + z * cosX;
        y = y1; z = z1;

        double x2 = x * cosY + z * sinY, z2 = -x * sinY + z * cosY;
        x = x2; z = z2;

        double x3 = x * cosZ - y * sinZ, y3 = x * sinZ + y * cosZ;
        x = x3 + cx; y = y3 + cy; z = z + cz;

        double denom = (viewer_dist + z) > 0.1 ? (viewer_dist + z) : 0.1;
        double factor = fov / denom;
        proj[i][0] = (int)(x * factor + half_w);
        proj[i][1] = (int)(-y * factor + half_h);
    }

    const int edges[12][2] = {
        {0, 1}, {1, 2}, {2, 3}, {3, 0},
        {4, 5}, {5, 6}, {6, 7}, {7, 4},
        {0, 4}, {1, 5}, {2, 6}, {3, 7}
    };

    for (int i = 0; i < 12; ++i) {
        DrawLineBuffer(pixels, pitch, w, h, proj[edges[i][0]][0], proj[edges[i][0]][1], proj[edges[i][1]][0], proj[edges[i][1]][1], color);
    }
}

// Рендер сразу N кубов из плоского массива [cx, cy, cz, size, rx, ry, rz]
EXPORT void cpp_render_cubes_batch(
    uint8_t* pixels, int pitch, int w, int h,
    const double* cubes_data, int count,
    uint32_t color, double fov, double viewer_dist
) {
    for (int c = 0; c < count; ++c) {
        const double* d = cubes_data + c * 7;
        cpp_render_cube(pixels, pitch, w, h, d[0], d[1], d[2], d[3], d[4], d[5], d[6], color, fov, viewer_dist);
    }
}

// Рендер всей 3D-сетки пола за 1 вызов
EXPORT void cpp_render_floor(
    uint8_t* pixels, int pitch, int w, int h,
    int size, int step, double y_pos,
    uint32_t color, double fov, double viewer_dist
) {
    double half_w = w * 0.5, half_h = h * 0.5;
    auto proj = [&](double x, double y, double z, int& sx, int& sy) {
        double denom = (viewer_dist + z) > 0.1 ? (viewer_dist + z) : 0.1;
        double f = fov / denom;
        sx = (int)(x * f + half_w);
        sy = (int)(-y * f + half_h);
    };

    for (int i = -size; i <= size; i += step) {
        int x0, y0, x1, y1;
        proj((double)i, y_pos, (double)-size, x0, y0);
        proj((double)i, y_pos, (double)size, x1, y1);
        DrawLineBuffer(pixels, pitch, w, h, x0, y0, x1, y1, color);

        proj((double)-size, y_pos, (double)i, x0, y0);
        proj((double)size, y_pos, (double)i, x1, y1);
        DrawLineBuffer(pixels, pitch, w, h, x0, y0, x1, y1, color);
    }
}

// --- 4. Сборка бинарного пакета ---
EXPORT int cpp_make_packet(uint16_t header_id, const char* payload, uint16_t len, uint8_t* out_buf) {
    out_buf[0] = (header_id >> 8) & 0xFF;
    out_buf[1] = header_id & 0xFF;
    out_buf[2] = (len >> 8) & 0xFF;
    out_buf[3] = len & 0xFF;
    if (len > 0 && payload) {
        std::memcpy(out_buf + 4, payload, len);
    }
    return 4 + len;
}
// --- 5. Физика и коллизии (AABB 2D/3D + Raycast) ---

// Проверка пересечения двух 2D-прямоугольников (AABB)
EXPORT int cpp_aabb_2d(
    double x1, double y1, double w1, double h1,
    double x2, double y2, double w2, double h2
) {
    return (x1 < x2 + w2 && x1 + w1 > x2 && y1 < y2 + h2 && y1 + h1 > y2) ? 1 : 0;
}

// Проверка пересечения двух 3D-боксов (по центрам cx,cy,cz и полным размерам sx,sy,sz)
EXPORT int cpp_aabb_3d(
    double x1, double y1, double z1, double sx1, double sy1, double sz1,
    double x2, double y2, double z2, double sx2, double sy2, double sz2
) {
    return (std::abs(x1 - x2) * 2.0 < (sx1 + sx2)) &&
           (std::abs(y1 - y2) * 2.0 < (sy1 + sy2)) &&
           (std::abs(z1 - z2) * 2.0 < (sz1 + sz2)) ? 1 : 0;
}

// Выталкивание игрока (2D) из твёрдой стены (возвращает 1 если было столкновение и корректирует x, y)
EXPORT int cpp_resolve_2d(
    double* px, double* py, double pw, double ph,
    double bx, double by, double bw, double bh
) {
    if (!cpp_aabb_2d(*px, *py, pw, ph, bx, by, bw, bh)) return 0;

    double overlap_left   = (*px + pw) - bx;
    double overlap_right  = (bx + bw) - *px;
    double overlap_top    = (*py + ph) - by;
    double overlap_bottom = (by + bh) - *py;

    double min_x = std::min(overlap_left, overlap_right);
    double min_y = std::min(overlap_top, overlap_bottom);

    if (min_x < min_y) {
        *px += (overlap_left < overlap_right) ? -overlap_left : overlap_right;
    } else {
        *py += (overlap_top < overlap_bottom) ? -overlap_top : overlap_bottom;
    }
    return 1;
}

// 3D Raycast (пересечение луча из (ox,oy,oz) в направлении (dx,dy,dz) с 3D-боксом)
// Возвращает дистанцию до попадания или -1.0 если промах
EXPORT double cpp_raycast_box(
    double ox, double oy, double oz,
    double dx, double dy, double dz,
    double bx, double by, double bz, double sx, double sy, double sz
) {
    double hx = sx * 0.5, hy = sy * 0.5, hz = sz * 0.5;
    double min_x = bx - hx, max_x = bx + hx;
    double min_y = by - hy, max_y = by + hy;
    double min_z = bz - hz, max_z = bz + hz;

    double tmin = -1e18, tmax = 1e18;

    auto slab = [&](double o, double d, double bmin, double bmax) -> bool {
        if (std::abs(d) < 1e-9) {
            return (o >= bmin && o <= bmax);
        }
        double inv_d = 1.0 / d;
        double t1 = (bmin - o) * inv_d;
        double t2 = (bmax - o) * inv_d;
        if (t1 > t2) std::swap(t1, t2);
        tmin = std::max(tmin, t1);
        tmax = std::min(tmax, t2);
        return tmin <= tmax;
    };

    if (!slab(ox, dx, min_x, max_x)) return -1.0;
    if (!slab(oy, dy, min_y, max_y)) return -1.0;
    if (!slab(oz, dz, min_z, max_z)) return -1.0;

    if (tmax < 0.0) return -1.0;
    return (tmin >= 0.0) ? tmin : tmax;
}

// Массовый Raycast по буферу кубов (формат буфера: [cx, cy, cz, size, rx, ry, rz] * count)
// Возвращает индекс ближайшего куба, в который попал луч (или -1), и записывает дистанцию в out_dist
EXPORT int cpp_raycast_cubes_batch(
    double ox, double oy, double oz,
    double dx, double dy, double dz,
    const double* cubes_data, int count,
    double max_dist, double* out_dist
) {
    int hit_idx = -1;
    double best_dist = max_dist;

    for (int i = 0; i < count; ++i) {
        const double* c = cubes_data + i * 7;
        double d = cpp_raycast_box(ox, oy, oz, dx, dy, dz, c[0], c[1], c[2], c[3], c[3], c[3]);
        if (d >= 0.0 && d < best_dist) {
            best_dist = d;
            hit_idx = i;
        }
    }
    *out_dist = (hit_idx != -1) ? best_dist : -1.0;
    return hit_idx;
}
// --- 3D-камера, Z-буфер и твёрдые кубы с освещением ---
static double g_cam_x = 0.0, g_cam_y = 0.0, g_cam_z = -5.0;
static double g_cam_yaw = 0.0, g_cam_pitch = 0.0;
static std::vector<float> g_zbuf;

// Очистка Z-буфера перед началом нового 3D-кадра
EXPORT void cpp_clear_zbuf(int w, int h) {
    size_t total = (size_t)w * (size_t)h;
    if (g_zbuf.size() != total) g_zbuf.resize(total);
    std::fill(g_zbuf.begin(), g_zbuf.end(), 1e9f);
}

// Установка позиции и углов камеры (в градусах)
EXPORT void cpp_set_camera(double x, double y, double z, double yaw, double pitch) {
    g_cam_x = x; g_cam_y = y; g_cam_z = z;
    g_cam_yaw = yaw; g_cam_pitch = pitch;
}

// Получение вектора взгляда камеры (для стрельбы рейкастом по прицелу)
EXPORT void cpp_get_camera_dir(double* out_dx, double* out_dy, double* out_dz) {
    const double PI = 3.14159265358979323846;
    double ry = g_cam_yaw * PI / 180.0;
    double rp = g_cam_pitch * PI / 180.0;
    *out_dx = std::sin(ry) * std::cos(rp);
    *out_dy = -std::sin(rp);
    *out_dz = std::cos(ry) * std::cos(rp);
}

// Умножение яркости цвета (0.0 .. 1.0) для простого затенения граней
static inline uint32_t ShadeColor(uint32_t col, double factor) {
    uint8_t r = (uint8_t)(((col >> 16) & 0xFF) * factor);
    uint8_t g = (uint8_t)(((col >> 8) & 0xFF) * factor);
    uint8_t b = (uint8_t)((col & 0xFF) * factor);
    return (col & 0xFF000000) | (r << 16) | (g << 8) | b;
}

// Заливка 2D-треугольника с проверкой Z-буфера
static void FillTriangleZ(
    uint8_t* pixels, int pitch, int w, int h,
    int x0, int y0, float z0,
    int x1, int y1, float z1,
    int x2, int y2, float z2,
    uint32_t color
) {
    if (y0 > y1) { std::swap(x0, x1); std::swap(y0, y1); std::swap(z0, z1); }
    if (y0 > y2) { std::swap(x0, x2); std::swap(y0, y2); std::swap(z0, z2); }
    if (y1 > y2) { std::swap(x1, x2); std::swap(y1, y2); std::swap(z1, z2); }

    int total_h = y2 - y0;
    if (total_h == 0) return;

    for (int i = 0; i < total_h; i++) {
        int y = y0 + i;
        if (y < 0 || y >= h) continue;

        bool second_half = i > y1 - y0 || y1 == y0;
        int seg_h = second_half ? y2 - y1 : y1 - y0;
        float alpha = (float)i / total_h;
        float beta  = (float)(i - (second_half ? y1 - y0 : 0)) / seg_h;

        int ax = x0 + (int)((x2 - x0) * alpha);
        float az = z0 + (z2 - z0) * alpha;

        int bx = second_half ? x1 + (int)((x2 - x1) * beta) : x0 + (int)((x1 - x0) * beta);
        float bz = second_half ? z1 + (z2 - z1) * beta : z0 + (z1 - z0) * beta;

        if (ax > bx) { std::swap(ax, bx); std::swap(az, bz); }
        int span = bx - ax;

        uint32_t* row_px = (uint32_t*)(pixels + y * pitch);
        float* row_z = g_zbuf.data() + y * w;

        for (int x = std::max(0, ax); x <= std::min(w - 1, bx); x++) {
            float phi = (span == 0) ? 1.0f : (float)(x - ax) / span;
            float z = az + (bz - az) * phi;
            if (z < row_z[x]) {
                row_z[x] = z;
                row_px[x] = color;
            }
        }
    }
}

// Рендер твёрдого 3D-куба с учётом камеры, Z-буфера и освещения граней
EXPORT void cpp_render_solid_cube(
    uint8_t* pixels, int pitch, int w, int h,
    double cx, double cy, double cz,
    double size, double rx, double ry, double rz,
    uint32_t base_color, double fov
) {
    const double PI = 3.14159265358979323846;
    double ax = rx * PI / 180.0, ay = ry * PI / 180.0, az = rz * PI / 180.0;
    double sinX = std::sin(ax), cosX = std::cos(ax);
    double sinY = std::sin(ay), cosY = std::cos(ay);
    double sinZ = std::sin(az), cosZ = std::cos(az);

    // Углы камеры (инвертируем для перевода мира в пространство камеры)
    double cyaw = -g_cam_yaw * PI / 180.0;
    double cpitch = -g_cam_pitch * PI / 180.0;
    double sYaw = std::sin(cyaw), cYaw = std::cos(cyaw);
    double sPitch = std::sin(cpitch), cPitch = std::cos(cpitch);

    double hs = size * 0.5;
    double verts[8][3] = {
        {-hs, -hs, -hs}, {hs, -hs, -hs}, {hs, hs, -hs}, {-hs, hs, -hs},
        {-hs, -hs,  hs}, {hs, -hs,  hs}, {hs, hs,  hs}, {-hs, hs,  hs}
    };

    int sx[8], sy[8];
    float sz[8];
    double half_w = w * 0.5, half_h = h * 0.5;

    for (int i = 0; i < 8; ++i) {
        double x = verts[i][0], y = verts[i][1], z = verts[i][2];

        // 1. Вращение самого куба
        double y1 = y * cosX - z * sinX, z1 = y * sinX + z * cosX; y = y1; z = z1;
        double x2 = x * cosY + z * sinY, z2 = -x * sinY + z * cosY; x = x2; z = z2;
        double x3 = x * cosZ - y * sinZ, y3 = x * sinZ + y * cosZ; x = x3; y = y3;

        // 2. Перенос в мировые координаты и сдвиг относительно камеры
        x += cx - g_cam_x;
        y += cy - g_cam_y;
        z += cz - g_cam_z;

        // 3. Поворот вокруг камеры (Yaw -> Pitch)
        double vx = x * cYaw + z * sYaw;
        double vz = -x * sYaw + z * cYaw;
        double vy = y * cPitch - vz * sPitch;
        vz = y * sPitch + vz * cPitch;

        if (vz < 0.1) vz = 0.1; // Отсечение ближней плоскостью
        double factor = fov / vz;
        sx[i] = (int)(vx * factor + half_w);
        sy[i] = (int)(-vy * factor + half_h);
        sz[i] = (float)vz;
    }

    // 12 треугольников (6 граней куба) + коэффициент яркости каждой грани
    const int tris[12][3] = {
        {0, 1, 2}, {0, 2, 3}, // Передняя
        {5, 4, 7}, {5, 7, 6}, // Задняя
        {4, 0, 3}, {4, 3, 7}, // Левая
        {1, 5, 6}, {1, 6, 2}, // Правая
        {3, 2, 6}, {3, 6, 7}, // Верхняя
        {4, 5, 1}, {4, 1, 0}  // Нижняя
    };
    const double shade[6] = { 0.85, 0.65, 0.75, 0.90, 1.00, 0.50 };

    for (int t = 0; t < 12; ++t) {
        int i0 = tris[t][0], i1 = tris[t][1], i2 = tris[t][2];
        // Отсечение невидимых задних граней (Backface Culling)
        int cross = (sx[i1] - sx[i0]) * (sy[i2] - sy[i0]) - (sy[i1] - sy[i0]) * (sx[i2] - sx[i0]);
        if (cross >= 0) continue;

        uint32_t col = ShadeColor(base_color, shade[t / 2]);
        FillTriangleZ(pixels, pitch, w, h, sx[i0], sy[i0], sz[i0], sx[i1], sy[i1], sz[i1], sx[i2], sy[i2], sz[i2], col);
    }
}

// Пакетный рендер твёрдых кубов
EXPORT void cpp_render_solid_cubes_batch(
    uint8_t* pixels, int pitch, int w, int h,
    const double* cubes_data, int count,
    uint32_t base_color, double fov
) {
    for (int c = 0; c < count; ++c) {
        const double* d = cubes_data + c * 7;
        cpp_render_solid_cube(pixels, pitch, w, h, d[0], d[1], d[2], d[3], d[4], d[5], d[6], base_color, fov);
    }
}
