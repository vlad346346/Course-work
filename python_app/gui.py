"""Графічний інтерфейс на tkinter: генерація, розв'язання, анімація, ручний режим, статистика."""
import random
import sys
import time
import tkinter as tk
from tkinter import messagebox, ttk

from charts import StatsWindow
from maze_core import STEP_CARVE, STEP_PATH, STEP_VISIT, MazeCore, MazeError
from renderers import RENDERERS
from stats import run_series

GRIDS = {"Прямокутна": "rect", "Гексагональна": "hex"}
# клавіша -> номер напрямку (слота сусіда) для кожної сітки
KEYS = {"rect": {"W": 0, "D": 1, "S": 2, "A": 3, "UP": 0, "RIGHT": 1, "DOWN": 2, "LEFT": 3},
        "hex": {"E": 0, "D": 1, "C": 2, "Z": 3, "A": 4, "Q": 5, "RIGHT": 1, "LEFT": 4}}
GENERATORS = {"Рекурсивний backtracker": "backtracker",
              "Алгоритм Прима": "prim",
              "Алгоритм Краскала": "kruskal"}
SOLVERS = {"BFS (пошук вширину)": "bfs",
           "A*": "astar",
           "Правило правої руки": "wallfollower"}

COLORS = {"bg": "#20232a", "passage": "#e8e8e8", "visit": "#7fb5ff",
          "path": "#ffd166", "start": "#2ecc71", "goal": "#e74c3c",
          "trail": "#c3a6ff", "player": "#8e44ad"}

CANVAS_W, CANVAS_H = 720, 480
FRAME_MS = 15
MIN_W, MAX_W, MIN_H, MAX_H = 3, 80, 3, 50


class MazeApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Генератор та розв'язувач лабіринтів")
        self.core = MazeCore()

        # стан поточного лабіринту
        self.maze_ready = False
        self.renderer = None
        self.cell_items, self.link_items = {}, {}
        self.cur = None                      # параметри останньої генерації
        self.gen_text, self.solve_text = "", ""

        # стан анімації
        self._job = None
        self._steps, self._idx, self._apply, self._done = [], 0, None, None
        self._prev_path = None
        self.paused = False

        # стан ручного режиму (None - гравець не грає)
        self.player = None
        self.moves, self.optimal, self.started = 0, 0, None

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------ інтерфейс
    def _build_ui(self):
        self.canvas = tk.Canvas(self, width=CANVAS_W, height=CANVAS_H,
                                bg=COLORS["bg"], highlightthickness=0)
        self.canvas.grid(row=0, column=0, padx=8, pady=8, sticky="nsew")
        self.canvas.bind("<KeyPress>", self._on_key)
        self.canvas.bind("<Button-1>", self._on_click)
        self.columnconfigure(0, weight=1)   # полотно займає все вільне місце
        self.rowconfigure(0, weight=1)
        panel = ttk.Frame(self)
        panel.grid(row=0, column=1, sticky="ns", padx=(0, 8), pady=8)

        self.grid_var = tk.StringVar(value=list(GRIDS)[0])
        self.w_var, self.h_var = tk.StringVar(value="30"), tk.StringVar(value="20")
        self.gen_var = tk.StringVar(value=list(GENERATORS)[0])
        self.seed_var = tk.StringVar()
        self.solver_var = tk.StringVar(value=list(SOLVERS)[0])
        self.animate_var = tk.BooleanVar(value=True)
        self.speed_var = tk.IntVar(value=8)
        self.stats_var = tk.StringVar(value="Лабіринт ще не створено")
        self.solve_var = tk.StringVar()

        box = ttk.LabelFrame(panel, text="Лабіринт")
        box.pack(fill="x", pady=4)
        self._row(box, "Сітка:", ttk.Combobox(
            box, textvariable=self.grid_var, values=list(GRIDS), state="readonly", width=22))
        self._row(box, f"Ширина ({MIN_W}-{MAX_W}):", ttk.Spinbox(
            box, from_=MIN_W, to=MAX_W, textvariable=self.w_var, width=6))
        self._row(box, f"Висота ({MIN_H}-{MAX_H}):", ttk.Spinbox(
            box, from_=MIN_H, to=MAX_H, textvariable=self.h_var, width=6))
        self._row(box, "Генератор:", ttk.Combobox(
            box, textvariable=self.gen_var, values=list(GENERATORS), state="readonly", width=22))
        self._row(box, "Seed (порожньо = випадковий):", ttk.Entry(
            box, textvariable=self.seed_var, width=12))

        box = ttk.LabelFrame(panel, text="Пошук шляху")
        box.pack(fill="x", pady=4)
        self._row(box, "Алгоритм:", ttk.Combobox(
            box, textvariable=self.solver_var, values=list(SOLVERS), state="readonly", width=22))

        box = ttk.LabelFrame(panel, text="Анімація")
        box.pack(fill="x", pady=4)
        ttk.Checkbutton(box, text="Показувати покроково",
                        variable=self.animate_var).pack(anchor="w", padx=4)
        self._row(box, "Швидкість:", ttk.Scale(
            box, from_=1, to=60, variable=self.speed_var, length=200))

        row = ttk.Frame(box)
        row.pack(fill="x", padx=4, pady=2)
        self.pause_btn = ttk.Button(row, text="Пауза", command=self.on_pause)
        self.pause_btn.pack(side="left", expand=True, fill="x")
        ttk.Button(row, text="Крок", command=self.on_step).pack(side="left", expand=True, fill="x")

        ttk.Button(panel, text="Згенерувати", command=self.on_generate).pack(fill="x", pady=2)
        self.solve_btn = ttk.Button(panel, text="Знайти шлях", command=self.on_solve)
        self.solve_btn.pack(fill="x", pady=2)
        ttk.Button(panel, text="Пройти самому", command=self.on_play).pack(fill="x", pady=2)
        row = ttk.Frame(panel)
        row.pack(fill="x", pady=2)
        self.series_var = tk.StringVar(value="30")
        ttk.Label(row, text="Лабіринтів у серії:").pack(side="left")
        ttk.Spinbox(row, from_=1, to=200, textvariable=self.series_var, width=5).pack(side="right")
        ttk.Button(panel, text="Статистика (графіки)", command=self.on_compare).pack(fill="x", pady=2)
        ttk.Button(panel, text="Зупинити анімацію", command=self._stop_anim).pack(fill="x", pady=2)

        box = ttk.LabelFrame(self, text="Статистика")
        box.grid(row=1, column=0, columnspan=2, sticky="ew", padx=8, pady=(0, 8))
        for var in (self.stats_var, self.solve_var):   # генерація | пошук шляху
            ttk.Label(box, textvariable=var, justify="left", width=45,
                      wraplength=360).pack(side="left", anchor="nw", padx=8, pady=4)

    @staticmethod
    def _row(parent, label, widget):
        f = ttk.Frame(parent)
        f.pack(fill="x", padx=4, pady=2)
        ttk.Label(f, text=label).pack(anchor="w")
        widget.pack(anchor="w", fill="x")

    # ------------------------------------------------------------- дії
    def _read_params(self):
        try:
            w, h = int(self.w_var.get()), int(self.h_var.get())
        except ValueError:
            raise ValueError("Ширина і висота мають бути цілими числами")
        if not (MIN_W <= w <= MAX_W and MIN_H <= h <= MAX_H):
            raise ValueError(f"Ширина має бути {MIN_W}-{MAX_W}, висота {MIN_H}-{MAX_H}")
        text = self.seed_var.get().strip()
        try:
            seed = int(text) if text else random.randrange(1, 2 ** 31)
        except ValueError:
            raise ValueError("Seed має бути цілим числом")
        if not (0 <= seed < 2 ** 32):
            raise ValueError("Seed має бути від 0 до 4294967295")
        return w, h, seed

    def on_generate(self):
        self._stop_anim()
        self.player = None
        try:
            w, h, seed = self._read_params()
            grid, algo = GRIDS[self.grid_var.get()], GENERATORS[self.gen_var.get()]
            self.core.generate(grid, w, h, algo, seed)
        except (ValueError, MazeError) as e:
            messagebox.showerror("Помилка", str(e))
            return
        self.cur = dict(grid=grid, w=w, h=h, gen=algo, seed=seed)
        self.maze_ready = False
        self._build_canvas(grid, w, h)

        s = self.core.stats()
        self.gen_text = (f"Розмір: {w}×{h} ({w * h} клітинок)\nSeed: {seed}\n"
                         f"Генерація: {s['gen_ms']:.3f} мс\n"
                         f"Тупиків: {s['dead_ends']}\nРозгалужень: {s['branch_points']}")
        self.solve_text = ""
        self._update_stats()
        self._play(self.core.gen_steps(), self._gen_step, self._gen_done)

    def on_solve(self):
        if not self.maze_ready:
            messagebox.showinfo("Лабіринт", "Спершу згенеруйте лабіринт і дочекайтесь кінця анімації.")
            return
        self._stop_anim()
        self.player = None
        self._reset_colors()
        algo = SOLVERS[self.solver_var.get()]
        n = self.core.cell_count()
        try:
            self.core.solve(algo, 0, n - 1)
        except MazeError as e:
            messagebox.showerror("Помилка", str(e))
            return
        self._prev_path = None
        self._play(self.core.solve_steps(), self._solve_step, self._solve_done)

    def on_compare(self):
        if not self.cur:
            messagebox.showinfo("Статистика", "Спершу згенеруйте лабіринт.")
            return
        try:
            count = int(self.series_var.get())
            if not 1 <= count <= 200:
                raise ValueError
        except ValueError:
            messagebox.showerror("Помилка", "Кількість лабіринтів: ціле число 1-200")
            return
        self._stop_anim()
        c = self.cur
        gen_names = {v: k for k, v in GENERATORS.items()}
        solver_names = {v: k for k, v in SOLVERS.items()}
        self.config(cursor="watch")
        self.update_idletasks()
        try:
            gen_avg, solve_avg = run_series(c["grid"], c["w"], c["h"], list(gen_names),
                                            list(solver_names), c["seed"], count)
        except MazeError as e:
            messagebox.showerror("Помилка", str(e))
            return
        finally:
            self.config(cursor="")
        grid_name = {v: k for k, v in GRIDS.items()}[c["grid"]]
        subtitle = (f"{grid_name} сітка {c['w']}×{c['h']}, середнє по {count} лабіринтах "
                    f"(seed від {c['seed']})")
        StatsWindow(self, subtitle, gen_avg, solve_avg, gen_names, solver_names)

    # ------------------------------------------------------- ручний режим
    def on_play(self):
        if not self.maze_ready:
            messagebox.showinfo("Лабіринт", "Спершу згенеруйте лабіринт і дочекайтесь кінця анімації.")
            return
        self._stop_anim()
        self._reset_colors()
        self.core.solve("bfs", 0, self.core.cell_count() - 1)
        self.optimal = len(self.core.path()) - 1
        self.player, self.moves, self.started = 0, 0, None
        self.canvas.itemconfig(self.cell_items[0], fill=COLORS["player"])
        self.canvas.focus_set()
        hint = ("стрілки або WASD" if self.cur["grid"] == "rect"
                else "Q, E, A, D, Z, C (шість напрямків)")
        self.solve_text = f"\n\nВаш хід: {hint} або клік по сусідній клітинці"
        self._update_stats()

    def _on_key(self, event):
        if self.player is None:
            return
        key = event.keysym.upper()
        # у Windows keycode літери не залежить від розкладки (працює і на українській)
        if sys.platform.startswith("win") and 65 <= event.keycode <= 90:
            key = chr(event.keycode)
        slot = KEYS[self.cur["grid"]].get(key)
        if slot is not None:
            self._move(self.core.neighbors(self.player)[slot])

    def _on_click(self, event):
        if self.player is None:
            return
        self.canvas.focus_set()
        hit = set(self.canvas.find_overlapping(event.x, event.y, event.x, event.y))
        for n in self.core.neighbors(self.player):
            if n >= 0 and self.cell_items[n] in hit:
                self._move(n)
                return

    def _move(self, target):
        a = self.player
        if target < 0 or (min(a, target), max(a, target)) not in self.link_items:
            return                       # там стіна
        if self.started is None:
            self.started = time.perf_counter()
        self.moves += 1
        self._paint(a, COLORS["trail"])
        if a == 0:
            self.canvas.itemconfig(self.cell_items[0], fill=COLORS["start"])
        self._paint_link(a, target, COLORS["trail"])
        self.player = target
        self.canvas.itemconfig(self.cell_items[target], fill=COLORS["player"])
        self.solve_text = f"\n\nКроків: {self.moves}"
        self._update_stats()
        if target == self.core.cell_count() - 1:
            self.player = None
            seconds = time.perf_counter() - self.started
            result = (f"Кроків: {self.moves}\nНайкоротший шлях: {self.optimal}\n"
                      f"Ефективність: {100 * self.optimal / self.moves:.0f}%\n"
                      f"Час: {seconds:.1f} с")
            self.solve_text = "\n\n" + result
            self._update_stats()
            messagebox.showinfo("Лабіринт пройдено!", result)

    # ----------------------------------------------------- малювання кроків
    def _build_canvas(self, grid, w, h):
        self.canvas.delete("all")
        self.update_idletasks()             # щоб дізнатись реальний розмір полотна
        cw = max(self.canvas.winfo_width(), 200)
        ch = max(self.canvas.winfo_height(), 200)
        self.renderer = RENDERERS[grid](w, h, cw, ch)
        self.cell_items = {c: self.renderer.create_cell(self.canvas, c, COLORS["bg"])
                           for c in range(w * h)}
        self.link_items = {}

    def _paint(self, c, color):
        # старт і фініш зберігають свій колір після завершення генерації
        if self.maze_ready and c in (0, self.core.cell_count() - 1):
            return
        self.canvas.itemconfig(self.cell_items[c], fill=color)

    def _paint_link(self, a, b, color):
        key = (min(a, b), max(a, b))
        if key in self.link_items:
            self.canvas.itemconfig(self.link_items[key], fill=color)

    def _gen_step(self, step):
        kind, a, b = step
        if kind != STEP_CARVE:
            return
        self._paint(a, COLORS["passage"])
        self._paint(b, COLORS["passage"])
        key = (min(a, b), max(a, b))
        self.link_items[key] = self.renderer.create_link(self.canvas, a, b, COLORS["passage"])

    def _gen_done(self):
        self.maze_ready = True
        self._mark_endpoints()

    def _solve_step(self, step):
        kind, a, b = step
        if kind == STEP_VISIT:
            self._paint(a, COLORS["visit"])
            if b >= 0:
                self._paint_link(a, b, COLORS["visit"])
        elif kind == STEP_PATH:
            self._paint(a, COLORS["path"])
            if self._prev_path is not None:
                self._paint_link(self._prev_path, a, COLORS["path"])
            self._prev_path = a

    def _solve_done(self):
        self._mark_endpoints()
        s = self.core.stats()
        if s["path_length"] == 0:
            self.solve_text = "\n\nШлях не знайдено"
        else:
            share = 100.0 * s["visited"] / self.core.cell_count()
            self.solve_text = (f"\n\nАлгоритм: {self.solver_var.get()}\n"
                               f"Довжина шляху: {s['path_length']}\n"
                               f"Відвідано клітинок: {s['visited']} ({share:.0f}%)\n"
                               f"Час пошуку: {s['solve_ms']:.3f} мс")
        self._update_stats()

    def _reset_colors(self):
        for c in self.cell_items:
            self._paint(c, COLORS["passage"])
        for a, b in self.link_items:
            self._paint_link(a, b, COLORS["passage"])
        self._mark_endpoints()
        self.solve_text = ""
        self._update_stats()

    def _mark_endpoints(self):
        n = self.core.cell_count()
        self.canvas.itemconfig(self.cell_items[0], fill=COLORS["start"])
        self.canvas.itemconfig(self.cell_items[n - 1], fill=COLORS["goal"])

    def _update_stats(self):
        self.stats_var.set(self.gen_text)
        self.solve_var.set(self.solve_text.strip())

    # ----------------------------------------------------------- анімація
    def _play(self, steps, apply_fn, done_fn):
        self._stop_anim()
        self._steps, self._idx, self._apply, self._done = steps, 0, apply_fn, done_fn
        if not self.animate_var.get():
            for s in steps:
                apply_fn(s)
            done_fn()
            return
        self._tick()

    def on_pause(self):
        if self._job is not None:          # анімація йде - зупиняємо
            self.after_cancel(self._job)
            self._job, self.paused = None, True
            self.pause_btn.config(text="Продовжити")
        elif self.paused:
            self._resume()
            self._tick()

    def on_step(self):
        if self._job is not None:
            self.on_pause()
        if self.paused:
            self._advance(1)

    def _resume(self):
        self.paused = False
        self.pause_btn.config(text="Пауза")

    def _tick(self):
        self._advance(int(self.speed_var.get()))
        if self._idx < len(self._steps):
            self._job = self.after(FRAME_MS, self._tick)

    def _advance(self, count):
        end = min(self._idx + count, len(self._steps))
        for s in self._steps[self._idx:end]:
            self._apply(s)
        self._idx = end
        if end >= len(self._steps):
            self._job = None
            self._resume()
            self._done()

    def _stop_anim(self):
        if self._job is not None or self.paused:
            if self._job is not None:
                self.after_cancel(self._job)
            self._job = None
            self._resume()
            # перервана генерація залишає неповний лабіринт, перервану розв'язку
            # можна просто перезапустити
            if self._apply == self._gen_step:
                self._finish_interrupted_generation()

    def _finish_interrupted_generation(self):
        for s in self._steps[self._idx:]:
            self._gen_step(s)
        self._gen_done()

    def _on_close(self):
        self._stop_anim()
        self.destroy()
