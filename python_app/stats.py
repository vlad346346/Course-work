"""Порівняння алгоритмів на серії лабіринтів (без графіки)."""
import csv

from maze_core import MazeCore

GEN_METRICS = {"dead_ends": "Тупики", "branch_points": "Розгалуження",
               "gen_ms": "Час генерації, мс"}
SOLVE_METRICS = {"path_length": "Довжина шляху, клітинок", "visited": "Відвідано клітинок",
                 "solve_ms": "Час пошуку, мс"}


def run_series(grid, w, h, generators, solvers, first_seed, count):
    """Повертає середні значення: (по генераторах, по парах генератор+розв'язувач).

    Усі алгоритми отримують однакові seed, тому порівняння чесне.
    """
    core = MazeCore()
    gen_avg = {g: dict.fromkeys(GEN_METRICS, 0.0) for g in generators}
    solve_avg = {(g, s): dict.fromkeys(SOLVE_METRICS, 0.0)
                 for g in generators for s in solvers}
    for g in generators:
        for i in range(count):
            core.generate(grid, w, h, g, (first_seed + i) % 2 ** 32)
            st = core.stats()
            for m in GEN_METRICS:
                gen_avg[g][m] += st[m] / count
            for s in solvers:
                core.solve(s, 0, w * h - 1)
                st = core.stats()
                for m in SOLVE_METRICS:
                    solve_avg[g, s][m] += st[m] / count
    return gen_avg, solve_avg


def save_csv(path, gen_avg, solve_avg, gen_names, solver_names):
    # utf-8-sig і ";" - щоб Excel правильно відкрив кирилицю та стовпці
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        out = csv.writer(f, delimiter=";")
        out.writerow(["Генератор", *GEN_METRICS.values()])
        for g, row in gen_avg.items():
            out.writerow([gen_names[g], *(f"{row[m]:.3f}".replace(".", ",") for m in GEN_METRICS)])
        out.writerow([])
        out.writerow(["Генератор", "Розв'язувач", *SOLVE_METRICS.values()])
        for (g, s), row in solve_avg.items():
            out.writerow([gen_names[g], solver_names[s],
                          *(f"{row[m]:.3f}".replace(".", ",") for m in SOLVE_METRICS)])
