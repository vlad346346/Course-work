"""Вікно зі стовпчиковими діаграмами статистики (лише tkinter)."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from stats import GEN_METRICS, SOLVE_METRICS, save_csv

W, H = 760, 400
LEFT, RIGHT, TOP, BOTTOM = 60, 20, 60, 40
PALETTE = ("#4c78a8", "#f58518", "#54a24b")


def draw_bars(canvas, title, groups, series, values):
    """values[i][j] - значення серії j у групі i."""
    canvas.create_text(W / 2, 16, text=title, font=("Arial", 12, "bold"))
    for j, name in enumerate(series):          # легенда
        x = LEFT + j * 220
        if len(series) > 1:
            canvas.create_rectangle(x, 34, x + 12, 46, fill=PALETTE[j], width=0)
            canvas.create_text(x + 18, 40, text=name, anchor="w")
    top = max(max(row) for row in values) * 1.1 or 1
    base, height = H - BOTTOM, H - BOTTOM - TOP
    for k in range(5):                         # горизонтальна шкала
        y = base - height * k / 4
        canvas.create_line(LEFT, y, W - RIGHT, y, fill="#dddddd")
        canvas.create_text(LEFT - 6, y, text=f"{top * k / 4:.3g}", anchor="e")
    group_w = (W - LEFT - RIGHT) / len(groups)
    bar_w = min(70, group_w * 0.8 / len(series))
    for i, group in enumerate(groups):
        center = LEFT + group_w * (i + 0.5)
        for j, v in enumerate(values[i]):
            x = center + (j - len(series) / 2) * bar_w
            y = base - height * v / top
            canvas.create_rectangle(x + 2, y, x + bar_w - 2, base, fill=PALETTE[j], width=0)
            canvas.create_text(x + bar_w / 2, y - 8, text=f"{v:.3g}", font=("Arial", 9))
        canvas.create_text(center, base + 14, text=group)


class StatsWindow(tk.Toplevel):
    def __init__(self, parent, subtitle, gen_avg, solve_avg, gen_names, solver_names):
        super().__init__(parent)
        self.title("Статистика алгоритмів")
        ttk.Label(self, text=subtitle).pack(padx=8, pady=(8, 0))
        book = ttk.Notebook(self)
        book.pack(padx=8, pady=8)
        gens = list(gen_avg)
        groups = [gen_names[g] for g in gens]
        for metric, title in GEN_METRICS.items():
            draw_bars(self._tab(book, title), title, groups, [""],
                      [[gen_avg[g][metric]] for g in gens])
        solvers = list(solver_names)
        for metric, title in SOLVE_METRICS.items():
            draw_bars(self._tab(book, title.split(",")[0]), title, groups,
                      [solver_names[s] for s in solvers],
                      [[solve_avg[g, s][metric] for s in solvers] for g in gens])

        def export():
            path = filedialog.asksaveasfilename(parent=self, defaultextension=".csv",
                                                filetypes=[("CSV", "*.csv")])
            if not path:
                return
            try:
                save_csv(path, gen_avg, solve_avg, gen_names, solver_names)
            except OSError as e:
                messagebox.showerror("Помилка", str(e), parent=self)

        ttk.Button(self, text="Зберегти таблицю (CSV)", command=export).pack(pady=(0, 8))

    @staticmethod
    def _tab(book, name):
        canvas = tk.Canvas(book, width=W, height=H, bg="white", highlightthickness=0)
        book.add(canvas, text=name)
        return canvas
