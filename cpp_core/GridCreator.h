#pragma once
#include <memory>
#include <stdexcept>
#include "RectGrid.h"
#include "HexGrid.h"

// Factory Method (GoF): базовий творець задає спільний порядок створення сітки,
// а який саме клас створити, вирішує нащадок у методі makeGrid().
class GridCreator {
public:
    virtual ~GridCreator() = default;
    std::unique_ptr<Grid> create(int w, int h) const {
        if (w < 2 || h < 2 || w > 1000 || h > 1000)
            throw std::invalid_argument("Grid size must be from 2 to 1000");
        return makeGrid(w, h);
    }
protected:
    virtual std::unique_ptr<Grid> makeGrid(int w, int h) const = 0;
};

class RectGridCreator : public GridCreator {
protected:
    std::unique_ptr<Grid> makeGrid(int w, int h) const override {
        return std::make_unique<RectGrid>(w, h);
    }
};

class HexGridCreator : public GridCreator {
protected:
    std::unique_ptr<Grid> makeGrid(int w, int h) const override {
        return std::make_unique<HexGrid>(w, h);
    }
};
