# Діаграма класів
![Діаграма класів](class_diagram.png)

```mermaid
classDiagram
    class Grid {
        <<abstract>>
        +width int
        +height int
        +neighbors(cell) list
        +link(a, b)
        +isLinked(a, b) bool
        +cellCount() int
    }
    class RectGrid
    class HexGrid
    Grid <|-- RectGrid
    Grid <|-- HexGrid

    class GeneratorAlgorithm {
        <<interface>>
        +generate(grid, seed)
    }
    class RecursiveBacktracker
    class PrimGenerator
    class KruskalGenerator
    GeneratorAlgorithm <|.. RecursiveBacktracker
    GeneratorAlgorithm <|.. PrimGenerator
    GeneratorAlgorithm <|.. KruskalGenerator

    class SolverAlgorithm {
        <<interface>>
        +solve(grid, start, goal) Result
    }
    class BFSSolver
    class AStarSolver
    class WallFollowerSolver
    SolverAlgorithm <|.. BFSSolver
    SolverAlgorithm <|.. AStarSolver
    SolverAlgorithm <|.. WallFollowerSolver

    class StepObserver {
        <<interface>>
        +onStep(step)
    }
    class MazeFactory {
        +gridCreator(type) GridCreator
        +createGenerator(name) GeneratorAlgorithm
        +createSolver(name) SolverAlgorithm
    }
    class MazeFacade {
        +generate(...)
        +solve(...)
            }
    class Statistics {
        +deadEnds int
        +branchPoints int
        +pathLength int
        +visitedCells int
        +genTimeMs double
        +solveTimeMs double
    }

    GeneratorAlgorithm ..> Grid
    SolverAlgorithm ..> Grid
    SolverAlgorithm ..> StepObserver
    GeneratorAlgorithm ..> StepObserver
    class GridCreator {
        <<abstract>>
        +create(w, h) Grid
        #makeGrid(w, h) Grid
    }
    class RectGridCreator
    class HexGridCreator
    GridCreator <|-- RectGridCreator
    GridCreator <|-- HexGridCreator
    GridCreator ..> Grid
    MazeFactory ..> GridCreator
    MazeFacade --> MazeFactory
    MazeFacade --> Statistics
```