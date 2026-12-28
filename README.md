# Packed-Index A* over Three PDB Partition Readings

Optimal solver for the 4x4 sliding 15-puzzle, entered in
[Sliding 15-Puzzle Blitz: Fastest Solver](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
on [make.fun](https://make.fun).

![competition](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)
![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/linjiangyu52-coder/sliding-15-puzzle-blitz-p1116/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/linjiangyu52-coder/sliding-15-puzzle-blitz-p1116/reward.svg)

## How it works

The 15 tiles are split three ways into disjoint groups of five (rows,
columns and blocks). For each group, a pattern-database table built
offline by 0-1 BFS holds, for every placement of the group's tiles
plus the blank, the fewest slides of the group's tiles that brings
them home while the blank slides freely through the other tiles.
Within one partition the three group values add up to an admissible
bound, and the heuristic is the largest of the three partition sums.
The nine tables ship LZMA-compressed in `tables.xz`.

A table index packs the blank's cell and the five tile cells as
nibbles, so sliding a tile changes each of the nine indices by a
small signed delta. All nine indices live in one Python integer, one
32-bit field each, and a precomputed table gives the whole packed
delta for every move: a child node's heuristic costs one big-integer
addition plus nine byte lookups.

Search is A* over the 64-bit nibble-packed board, expanding in order
of `f = g + h` and breaking ties towards deeper nodes. The first
time the goal is popped, its `g` is the proven optimum.

## Run

```sh
python3 main.py < boards.txt
```

Input is boards back to back, 16 integers each (0 is the blank);
output is the optimal number of slides per board, one per line.
