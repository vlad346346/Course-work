"""Візуалізація сітки на tkinter.Canvas.

Кожен тип сітки має свій рендерер (Strategy). Для нової сітки (гекс, коло...)
достатньо написати новий клас і додати його в RENDERERS.
"""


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


RENDERERS = {"rect": RectRenderer}
