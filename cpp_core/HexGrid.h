#pragma once
#include <algorithm>
#include <cstdlib>
#include "Grid.h"

// Гексагональна сітка (шестикутники вершиною вгору, непарні ряди зсунуті праворуч).
// Слоти сусідів за годинниковою стрілкою: 0=NE, 1=E, 2=SE, 3=SW, 4=W, 5=NW
class HexGrid : public Grid {
public:
    HexGrid(int w, int h) : Grid(w, h) {
        initCells(w * h);
        for (int y = 0; y < h; ++y)
            for (int x = 0; x < w; ++x) {
                int s = y % 2;   // зсув ряду
                slots_[y * w + x] = {
                    at(x + s, y - 1),     at(x + 1, y), at(x + s, y + 1),
                    at(x + s - 1, y + 1), at(x - 1, y), at(x + s - 1, y - 1)
                };
            }
    }
    // Відстань у кубічних координатах: допустима евристика для A*
    double distance(int a, int b) const override {
        int ay = a / width_, by = b / width_;
        int aq = a % width_ - (ay - ay % 2) / 2;
        int bq = b % width_ - (by - by % 2) / 2;
        int dq = aq - bq, dr = ay - by;
        return std::max({ std::abs(dq), std::abs(dr), std::abs(dq + dr) });
    }
    const char* typeName() const override { return "hex"; }
private:
    int at(int x, int y) const {
        return (x >= 0 && x < width_ && y >= 0 && y < height_) ? y * width_ + x : -1;
    }
};
