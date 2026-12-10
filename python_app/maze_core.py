"""Обгортка над C++ ядром (maze.dll / libmaze.so) на основі ctypes.

Решта Python-коду працює лише з класом MazeCore і не знає про ctypes.
"""
import ctypes as C
import os
import sys

STEP_CARVE, STEP_VISIT, STEP_PATH = 0, 1, 2


class MazeError(Exception):
    """Помилка, яку повернуло C++ ядро."""


def _library_path():
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cpp_core")
    if sys.platform.startswith("win"):
        name = "maze.dll"
    elif sys.platform == "darwin":
        name = "libmaze.dylib"
    else:
        name = "libmaze.so"
    return os.path.normpath(os.path.join(base, name))


_lib = None


def _load():
    """Завантажує бібліотеку один раз і описує типи аргументів функцій."""
    global _lib
    if _lib is not None:
        return _lib
    path = _library_path()
    if not os.path.exists(path):
        raise MazeError(
            f"Не знайдено {path}\nСпершу зберіть ядро:\n"
            "  cd cpp_core && g++ -std=c++17 -shared -static -o maze.dll bridge.cpp")
    lib = C.CDLL(path)
    vp, ci, pi = C.c_void_p, C.c_int, C.POINTER(C.c_int)

    lib.maze_create.restype = vp
    lib.maze_destroy.argtypes = [vp]
    lib.maze_generate.argtypes = [vp, C.c_char_p, ci, ci, C.c_char_p, C.c_uint]
    lib.maze_generate.restype = ci
    lib.maze_solve.argtypes = [vp, C.c_char_p, ci, ci]
    lib.maze_solve.restype = ci
    lib.maze_last_error.argtypes = [vp]
    lib.maze_last_error.restype = C.c_char_p
    for name in ("maze_cell_count", "maze_edge_count", "maze_gen_step_count",
                 "maze_solve_step_count", "maze_path_length"):
        getattr(lib, name).argtypes = [vp]
        getattr(lib, name).restype = ci
    for name in ("maze_get_edges", "maze_get_gen_steps",
                 "maze_get_solve_steps", "maze_get_path"):
        getattr(lib, name).argtypes = [vp, pi]
    lib.maze_get_neighbors.argtypes = [vp, ci, pi]
    lib.maze_get_neighbors.restype = ci
    lib.maze_get_stats.argtypes = [vp, C.POINTER(C.c_double)]
    _lib = lib
    return lib


class MazeCore:
    def __init__(self):
        self._lib = _load()
        self._h = C.c_void_p(self._lib.maze_create())

    def __del__(self):
        try:
            self._lib.maze_destroy(self._h)
        except Exception:
            pass

    def _check(self, rc):
        if rc != 0:
            raise MazeError(self._lib.maze_last_error(self._h).decode("utf-8", "replace"))

    # ---- команди ----
    def generate(self, grid, width, height, algo, seed):
        self._check(self._lib.maze_generate(
            self._h, grid.encode(), width, height, algo.encode(), seed))

    def solve(self, algo, start, goal):
        self._check(self._lib.maze_solve(self._h, algo.encode(), start, goal))

    # ---- результати ----
    def cell_count(self):
        return self._lib.maze_cell_count(self._h)

    def _read_ints(self, count, getter):
        if count == 0:
            return []
        buf = (C.c_int * count)()
        getter(self._h, buf)
        return list(buf)

    def neighbors(self, cell):
        buf = (C.c_int * 6)()
        n = self._lib.maze_get_neighbors(self._h, cell, buf)
        return list(buf[:n])

    def edges(self):
        flat = self._read_ints(2 * self._lib.maze_edge_count(self._h),
                               self._lib.maze_get_edges)
        return list(zip(flat[0::2], flat[1::2]))

    def _triples(self, count, getter):
        flat = self._read_ints(3 * count, getter)
        return list(zip(flat[0::3], flat[1::3], flat[2::3]))

    def gen_steps(self):
        return self._triples(self._lib.maze_gen_step_count(self._h),
                             self._lib.maze_get_gen_steps)

    def solve_steps(self):
        return self._triples(self._lib.maze_solve_step_count(self._h),
                             self._lib.maze_get_solve_steps)

    def path(self):
        return self._read_ints(self._lib.maze_path_length(self._h), self._lib.maze_get_path)

    def stats(self):
        buf = (C.c_double * 6)()
        self._lib.maze_get_stats(self._h, buf)
        keys = ("dead_ends", "branch_points", "path_length",
                "visited", "gen_ms", "solve_ms")
        d = dict(zip(keys, buf))
        for k in ("dead_ends", "branch_points", "path_length", "visited"):
            d[k] = int(d[k])
        return d
