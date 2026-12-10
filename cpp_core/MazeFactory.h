#pragma once
#include <memory>
#include <string>
#include <stdexcept>
#include "GridCreator.h"
#include "Generators.h"
#include "Solvers.h"

// Вибір об'єктів за назвою, яка приходить із Python
class MazeFactory {
public:
    static std::unique_ptr<GridCreator> gridCreator(const std::string& type) {
        if (type == "rect") return std::make_unique<RectGridCreator>();
        if (type == "hex")  return std::make_unique<HexGridCreator>();
        throw std::invalid_argument("Unknown grid type: " + type);
    }
    static std::unique_ptr<GeneratorAlgorithm> createGenerator(const std::string& name) {
        if (name == "backtracker") return std::make_unique<RecursiveBacktracker>();
        if (name == "prim")        return std::make_unique<PrimGenerator>();
        if (name == "kruskal")     return std::make_unique<KruskalGenerator>();
        throw std::invalid_argument("Unknown generator: " + name);
    }
    static std::unique_ptr<SolverAlgorithm> createSolver(const std::string& name) {
        if (name == "bfs")          return std::make_unique<BFSSolver>();
        if (name == "astar")        return std::make_unique<AStarSolver>();
        if (name == "wallfollower") return std::make_unique<WallFollowerSolver>();
        throw std::invalid_argument("Unknown solver: " + name);
    }
};
