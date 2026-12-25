# 🚀 DaveEngine

**DaveEngine** — гибридный 2D/3D игровой движок и собственный скриптовый язык программирования (`.dave`), объединяющий простой, читаемый синтаксис в духе Python/C и нативную производительность компилируемого **C++**.

---

## 🎯 Зачем создавался DaveEngine?

Многие начинающие и инди-разработчики сталкиваются с выбором:
* **Писать на чистом Python** — легко и быстро, но при отрисовке тысяч 3D-объектов или сложном поиске пути FPS падает до минимума.
* **Писать целиком на C++** — максимально быстро, но разработка превращается в долгую борьбу с указателями, сборкой и громоздким кодом.

**DaveEngine решает эту проблему:** вся игровая логика пишется на лаконичном языке **Dave**, а тяжёлые вычисления (3D-рендеринг с Z-буфером, трассировка лучей, физика коллизий и поиск пути A*) вынесены в нативную C++-библиотеку `dave_core.dll` с передачей данных без копирования памяти (**Zero-Copy**). 

Если на компьютере пользователя нет C++-компилятора, движок не падает, а автоматически переключается на резервный Python-модуль (`fallback.py`).

---

## ⚡ Производительность (Бенчмарки)

Замеры проведены на сцене с разрешением `800×600` (32-bit Surface) при сравнении C++-ядра (`dave_core.dll`) и чистого Python:

| Задача | Нагрузка | Python + Pygame | DaveEngine (C++) | Ускорение |
| :--- | :--- | :---: | :---: | :---: |
| **3D Каркасный рендер** | 10 000 кубов (120 000 линий) | 263.02 мс | **1.73 мс** | **152x** |
| **3D Каркасный рендер** | 15 000 кубов (180 000 линий) | 318.26 мс | **2.47 мс** | **129x** |
| **3D Твёрдый рендер (Z-буфер)** | 15 000 кубов (180 000 треугольников + свет) | — | **9.67 мс** (~103 FPS) | **Нативно** |
| **3D Raycast (стрельба)** | Проверка луча по 10 000 кубам | 8.71 мс | **0.101 мс** | **86x** |
| **Поиск пути ИИ (A\*)** | Лабиринт `150×150` (22 500 клеток) | 10.11 мс | **0.350 мс** | **29x** |

---

## 📝 Синтаксис языка Dave (`.dave`)

Язык поддерживает как привычные отступы, так и **фигурные скобки `{ }`**, явную типизацию (`int`, `float`, `str`, `bool`, `var`), бесконечные циклы `forever` и объявление функций через ключевое слово **`fus`** (*Function Use*).

```c
// Объявление функции и работа с 3D-буфером
fus spawn_cubes(int count) {
    var buf = gfx3d.buffer(count)
    for i in range(count) {
        gfx3d.set_cube(buf, i, (i % 10 - 5) * 2.5, 0.0, (i // 10) * 3.0 + 5.0, 1.0, 0, 0, 0)
    }
    return buf
}

gfx.init(1000, 700, "Моя игра на Dave")
gfx.mouse_lock(True)

var cubes = spawn_cubes(100)
float yaw = 0.0

while gfx.loop(60) {
    if gfx.key("ESC") { sys.exit() }

    var m = gfx.mouse()
    yaw += m.dx * 0.15
    gfx3d.camera(0, 0.5, -8, yaw, 0)

    gfx.fill("black")
    gfx3d.floor(20, 2, -2.0, "gray")
    gfx3d.solid_cubes(cubes, "cyan")
}
```

---

## 📦 Встроенные библиотеки и команды

В языке Dave все модули доступны сразу без `import` (для подключения своих `.dave`-файлов из папки `libs` используется команда `use("имя_файла")`):

### Базовые команды
* `say(...)` / `endl(...)` — вывод текста в консоль.
* `input(prompt)` — ввод текста с клавиатуры.
* `use("module")` — импорт пользовательского `.dave`-скрипта.

### Игровые и графические модули (C++ ускорение)
* **`gfx` (2D-графика, окно и ввод):**
  * `gfx.init(w, h, title)`, `gfx.loop(fps)`, `gfx.fill(color)`
  * `gfx.rect(x, y, w, h, color)`, `gfx.circle(x, y, r, color)`, `gfx.line(x1, y1, x2, y2, color, width)`
  * `gfx.text(txt, x, y, size, color)`, `gfx.rgb(r, g, b)`
  * `gfx.text_sprite(art, px)`, `gfx.load_sprite(path, w, h)`, `gfx.draw(sprite, x, y)`
  * `gfx.key("W" / "SPACE" / "ESC")`, `gfx.mouse()` (`.x`, `.y`, `.dx`, `.dy`, `.click`, `.right`), `gfx.mouse_lock(True/False)`
* **`gfx3d` (3D-движок и Z-буфер):**
  * `gfx3d.cube(...)` / `gfx3d.cubes(buf, color)` — проволочные 3D-кубы.
  * `gfx3d.solid_cube(...)` / `gfx3d.solid_cubes(buf, color)` — твёрдые 3D-кубы с заливкой граней, затенением и Z-буфером.
  * `gfx3d.buffer(count)`, `gfx3d.set_cube(buf, idx, x, y, z, size, rx, ry, rz)` — Zero-Copy буферы.
  * `gfx3d.camera(x, y, z, yaw, pitch)`, `gfx3d.camera_dir()`, `gfx3d.floor(size, step, y, color)`, `gfx3d.line(p1, p2, color, w)`
* **`phys` (Физика и Raycast):**
  * `phys.aabb2d(...)`, `phys.aabb3d(...)` — проверка пересечения хитбоксов.
  * `phys.resolve2d(px, py, pw, ph, bx, by, bw, bh)` — выталкивание игрока из стен/платформ.
  * `phys.raycast_box(...)`, `phys.raycast_cubes(origin, dir, buf, max_dist)` — быстрая трассировка луча (для стрельбы).
* **`bot` (Игровой ИИ):**
  * `bot.find_path(grid, start, goal)`, `bot.update_map(grid)` — кэшированный поиск пути A*.
  * `bot.chase(my_x, my_y, target_x, target_y, speed)` — расчёт вектора преследования.
  * `bot.best_move(scores_dict)` — выбор лучшего хода.
* **`audio` (Звук):**
  * `audio.play(path, volume)`, `audio.beep(freq, duration_ms)`

### Системные и сетевые модули
* **`net`:** `net.get(url)`, `net.post(url, data)`, `net.download(url, path)`, `net.get_ip()`, `net.public_ip()`, `net.check_port(host, port)`, `net.make_packet(id, text)`, `net.unpack_packet(pkt)`, `net.send_udp(...)`, `net.listen_udp(...)`.
* **`file`:** `file.read(path)`, `file.write(path, text)`, `file.append(...)`, `file.exists(path)`, `file.delete(path)`, `file.mkdir(path)`, `file.list(path)`.
* **`math`:** `math.rand(a, b)`, `math.choice(list)`, `math.sqrt(x)`, `math.sin(x)`, `math.cos(x)`, `math.round(...)`, `math.abs(x)`, `math.min(...)`, `math.max(...)`, `math.pi`.
* **`console`:** `console.clear()`, `console.color(text, color)`, `console.title(text)`, `console.wait(sec)`, `console.flush()`.
* **`sys` & `device`:** `sys.run(cmd)`, `sys.open_url(url)`, `sys.exit()`, `sys.accelerated`, `device.info()`, `device.drives()`, `device.copy(txt)`, `device.paste()`.
* **`parse`, `json`, `time`:** `parse.select(html, css)`, `parse.links(html)`, `parse.regex(txt, pat)`, `json.parse(...)`, `json.stringify(...)`, `time.now()`, `time.date()`, `time.timestamp()`.

---

## 🛠 Установка и запуск

1. **Установите Python-библиотеки:**
   ```bash
   pip install pygame-ce requests beautifulsoup4 psutil pyperclip
   ```
2. **Соберите C++-ускоритель (Windows + Visual Studio с C++):**
   ```bash
   python build.py
   ```
   *(Скрипт автоматически скомпилирует `dave_core.dll` и привяжет расширение `.dave` в системе для запуска двойным кликом).*
3. **Запустите демо-игру (`nuke.dave`):**
   ```bash
   python main.py
   ```

---

## 📄 Лицензия

Проект распространяется под лицензией **MIT** — свободно используйте движок для создания любых собственных 2D и 3D игр.
