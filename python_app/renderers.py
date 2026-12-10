"""Візуалізація сітки на tkinter.Canvas.

Кожен тип сітки має свій рендерер (Strategy). Для нової сітки (гекс, коло...)
достатньо написати новий клас і додати його в RENDERERS.
"""
import math


class GridRenderer:
    def __init__(self, width, height, canvas_w, canvas_h):
        self.width, self.height = width, height
        self.canvas_w, self.canvas_h = canvas_w, canvas_h

    def create_cell(self, canvas, c, fill):
        """Створює фігуру клітинки, повертає id."""
        raise NotImplementedError

    def create_link(self, canvas, a, b, fill):
        """Створює фігуру проходу між клітинками a і b, повертає id."""
        raise NotImplementedError


class RectRenderer(GridRenderer):
    """Лабіринт зображується як "коридори": клітинки - квадрати, проходи - перемички."""

    def __init__(self, width, height, canvas_w, canvas_h):
        super().__init__(width, height, canvas_w, canvas_h)
        self.size = max(4, min(canvas_w // width, canvas_h // height))
        self.gap = max(1, round(self.size * 0.18))
        self.ox = (canvas_w - self.size * width) // 2
        self.oy = (canvas_h - self.size * height) // 2

    def _origin(self, c):
        return (self.ox + (c % self.width) * self.size,
                self.oy + (c // self.width) * self.size)

    def create_cell(self, canvas, c, fill):
        x, y = self._origin(c)
        s, g = self.size, self.gap
        return canvas.create_rectangle(x + g, y + g, x + s - g, y + s - g,
                                       fill=fill, width=0)

    def create_link(self, canvas, a, b, fill):
        if a > b:
            a, b = b, a
        xa, ya = self._origin(a)
        xb, yb = self._origin(b)
        s, g = self.size, self.gap
        if ya == yb:      # горизонтальний прохід
            box = (xa + s - g, ya + g, xb + g, ya + s - g)
        else:             # вертикальний прохід
            box = (xa + g, ya + s - g, xa + s - g, yb + g)
        return canvas.create_rectangle(*box, fill=fill, width=0)


class HexRenderer(GridRenderer):
    """Шестикутники вершиною вгору; проходи - чотирикутні перемички."""

    def __init__(self, width, height, canvas_w, canvas_h):
        super().__init__(width, height, canvas_w, canvas_h)
        k = math.sqrt(3)
        self.r = min(canvas_w / (k * (width + 0.5)), canvas_h / (1.5 * height + 0.5))
        self.dx = k * self.r
        self.ox = (canvas_w - self.dx * (width + 0.5)) / 2 + self.dx / 2
        self.oy = (canvas_h - self.r * (1.5 * height + 0.5)) / 2 + self.r

    def _center(self, c):
        x, y = c % self.width, c // self.width
        return (self.ox + self.dx * (x + 0.5 * (y % 2)), self.oy + 1.5 * self.r * y)

    def _corners(self, c):
        cx, cy = self._center(c)
        r = self.r * 0.78
        return [(cx + r * math.cos(math.radians(60 * i - 30)),
                 cy + r * math.sin(math.radians(60 * i - 30))) for i in range(6)]

    def create_cell(self, canvas, c, fill):
        return canvas.create_polygon(self._corners(c), fill=fill, width=0)

    def create_link(self, canvas, a, b, fill):
        def edge(src, dst):      # два кути клітинки src, найближчі до dst
            tx, ty = self._center(dst)
            return sorted(self._corners(src),
                          key=lambda p: (p[0] - tx) ** 2 + (p[1] - ty) ** 2)[:2]

        cx, cy = self._center(a)
        points = sorted(edge(a, b) + edge(b, a),
                        key=lambda p: math.atan2(p[1] - (cy + self._center(b)[1]) / 2,
                                                 p[0] - (cx + self._center(b)[0]) / 2))
        return canvas.create_polygon(points, fill=fill, width=0)


RENDERERS = {"rect": RectRenderer, "hex": HexRenderer}
