# Six Readings of 4-4-4-3 Pattern Databases

Optimal solver for the 4x4 sliding 15-puzzle, entered in
[Sliding 15-Puzzle Blitz: Fastest Solver](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
on [make.fun](https://make.fun).

![competition](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)
![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/linjiangyu52-coder/sliding-15-puzzle-blitz-p1116/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/linjiangyu52-coder/sliding-15-puzzle-blitz-p1116/reward.svg)

## How it works

The 15 tiles are split into groups of 4, 4, 4 and 3 in several
shapes (rows, columns, blocks and three mixed shapes). For each
group, a pattern-database table built offline by 0-1 BFS holds, for
every placement of the group's tiles plus the blank, the fewest
slides of the group's tiles that brings them home while the blank
slides freely through the other tiles. Within one partition the four
group values add up to an admissible bound. The solver takes the
largest of six such sums: five partitions read normally and the
sixth read through the board's transpose symmetry, which reuses the
same tables for a genuinely different grouping. The tables ship
inside `main.py` as one LZMA-compressed, base85-encoded string.

A table index packs the blank's cell and the group tiles' cells as
nibbles, so sliding a tile changes each of the 24 indices by a small
signed delta. All 24 indices live in one Python integer, one 24-bit
field each, and a precomputed table gives the whole packed delta for
every move: a child node's heuristic costs one big-integer addition
plus 24 byte lookups.

Search is A* over the 64-bit nibble-packed board, expanding in order
of `f = g + h` and breaking ties towards deeper nodes. The first
time the goal is popped, its `g` is the proven optimum.

## Run

```sh
python3 main.py < boards.txt
```

Input is boards back to back, 16 integers each (0 is the blank);
output is the optimal number of slides per board, one per line.
