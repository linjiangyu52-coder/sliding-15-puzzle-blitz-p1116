#!/usr/bin/env python3
"""Optimal 15-puzzle solver: packed-index A* over three PDB partitions.

Reads boards from stdin (16 integers each, 0 = blank, boards back to
back) and prints, one per line, the minimum number of single-tile
slides that solves each board.  If stdin is empty it instead answers
every /input/*.in file into the matching /output/*.out file.

Heuristic.  The 15 tiles are split three ways into disjoint groups of
five (rows, columns and blocks).  For each group, a pattern-database
table built offline by 0-1 BFS holds, for every placement of the
group's tiles plus the blank, the fewest slides of the group's tiles
that brings them home while the blank slides freely through the other
tiles.  Within one partition the three group values add up to an
admissible bound (every slide moves a tile of exactly one group), and
the heuristic is the largest of the three partition sums.  The nine
tables ship LZMA-compressed in tables.xz next to this file.

Packed indices.  A table index packs the blank's cell and the five
tile cells as nibbles, so sliding a tile changes each of the nine
indices by a small signed delta.  All nine indices live in one Python
integer, one 32-bit field each (biased so a field never borrows from
its neighbour), and a precomputed table gives the whole packed delta
for every (blank, target cell, tile) move: a child node's heuristic
costs one big-integer addition plus nine byte lookups, with nothing
recomputed from the board.

Search.  A* over the 64-bit nibble-packed board, expanding in order
of f = g + h and breaking ties towards deeper nodes, which reaches
the goal after far fewer expansions than breadth-like tie-breaking.
The first time the goal is popped its g is the optimum, because h
never overestimates and changes by at most one per slide.
"""

import heapq
import lzma
import os
import sys

# Three partitions of the tiles into groups of five: rows, columns,
# blocks.  Table order in tables.xz follows this order.
PARTITIONS = (
    ((1, 2, 3, 4, 5), (6, 7, 8, 9, 10), (11, 12, 13, 14, 15)),
    ((1, 5, 9, 13, 2), (3, 7, 11, 15, 4), (6, 10, 14, 8, 12)),
    ((1, 2, 5, 6, 9), (3, 4, 7, 8, 12), (10, 11, 13, 14, 15)),
)

TABLE_SIZE = 1 << 24  # 16**6 nibble-packed placements (blank + 5 tiles)

NEIGHBORS = (
    (1, 4), (0, 2, 5), (1, 3, 6), (2, 7),
    (0, 5, 8), (1, 4, 6, 9), (2, 5, 7, 10), (3, 6, 11),
    (4, 9, 12), (5, 8, 10, 13), (6, 9, 11, 14), (7, 10, 15),
    (8, 13), (9, 12, 14), (10, 13, 15), (11, 14),
)

GOAL = sum((i + 1) << (4 * i) for i in range(15))
FIELD_MASK = (1 << 32) - 1
FIELD_BIAS = 1 << 23
PACKED_BIAS = sum(FIELD_BIAS << (32 * i) for i in range(9))


def load_tables():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tables.xz")
    with open(path, "rb") as fh:
        raw = memoryview(lzma.decompress(fh.read()))
    # Memoryview slices share the decompressed buffer: no 150 MB copy.
    return tuple(
        raw[i * TABLE_SIZE:(i + 1) * TABLE_SIZE] for i in range(9)
    )


T0, T1, T2, T3, T4, T5, T6, T7, T8 = load_tables()


def build_deltas():
    """Packed index delta for every (blank, target cell, tile) move."""
    slots = [[] for _ in range(16)]  # tile -> [(field, nibble shift)]
    field = 0
    for partition in PARTITIONS:
        for group in partition:
            for k, tile in enumerate(group):
                slots[tile].append((field, 4 * (k + 1)))
            field += 1
    delta = [0] * (16 * 16 * 16)
    for tile in range(1, 16):
        for blank in range(16):
            for nb in NEIGHBORS[blank]:
                # The blank nibble of every index moves blank -> nb;
                # the moved tile's nibble moves nb -> blank in the
                # three fields (one per partition) that hold it.
                d = [nb - blank] * 9
                for fid, shift in slots[tile]:
                    d[fid] += (blank - nb) << shift
                packed = 0
                for i in range(9):
                    packed += d[i] << (32 * i)
                delta[(blank << 8) | (nb << 4) | tile] = packed
    return delta


DELTA = build_deltas()


def heuristic(p):
    a = (T0[(p & FIELD_MASK) - FIELD_BIAS]
         + T1[((p >> 32) & FIELD_MASK) - FIELD_BIAS]
         + T2[((p >> 64) & FIELD_MASK) - FIELD_BIAS])
    b = (T3[((p >> 96) & FIELD_MASK) - FIELD_BIAS]
         + T4[((p >> 128) & FIELD_MASK) - FIELD_BIAS]
         + T5[((p >> 160) & FIELD_MASK) - FIELD_BIAS])
    c = (T6[((p >> 192) & FIELD_MASK) - FIELD_BIAS]
         + T7[((p >> 224) & FIELD_MASK) - FIELD_BIAS]
         + T8[((p >> 256) & FIELD_MASK) - FIELD_BIAS])
    if a >= b:
        return a if a >= c else c
    return b if b >= c else c


def solve(board):
    """Return the optimal number of slides for one board (16 ints)."""
    pos = [0] * 16
    packed = 0
    for cell, tile in enumerate(board):
        pos[tile] = cell
        packed |= tile << (4 * cell)
    pix = PACKED_BIAS
    field = 0
    for partition in PARTITIONS:
        for group in partition:
            index = pos[0]
            for k, tile in enumerate(group):
                index |= pos[tile] << (4 * (k + 1))
            pix += index << (32 * field)
            field += 1

    heap = [(heuristic(pix), 0, packed, pos[0], pix)]
    best_g = {packed: 0}
    push = heapq.heappush
    pop = heapq.heappop
    delta = DELTA
    neighbors = NEIGHBORS
    while heap:
        _f, neg_g, state, blank, p = pop(heap)
        g = -neg_g
        if best_g.get(state, -1) != g:
            continue
        if state == GOAL:
            return g
        g1 = g + 1
        base = blank << 8
        for nb in neighbors[blank]:
            tile = (state >> (4 * nb)) & 15
            nstate = state & ~(15 << (4 * nb)) | (tile << (4 * blank))
            if best_g.get(nstate, 1 << 30) <= g1:
                continue
            npix = p + delta[base | (nb << 4) | tile]
            best_g[nstate] = g1
            push(heap, (g1 + heuristic(npix), -g1, nstate, nb, npix))
    return -1  # unsolvable board; the brief promises solvable ones


def answer(data):
    numbers = list(map(int, data.split()))
    return [str(solve(numbers[i:i + 16]))
            for i in range(0, len(numbers) - 15, 16)]


def main():
    data = sys.stdin.buffer.read()
    if data.split():
        out = answer(data)
        sys.stdout.write("\n".join(out) + ("\n" if out else ""))
        return
    # Fallback: file-based grading layout, /input/<id>.in -> /output/<id>.out
    if os.path.isdir("/input"):
        os.makedirs("/output", exist_ok=True)
        for name in sorted(os.listdir("/input")):
            if not name.endswith(".in"):
                continue
            with open(os.path.join("/input", name), "rb") as fh:
                out = answer(fh.read())
            with open(os.path.join("/output", name[:-3] + ".out"), "w") as fh:
                fh.write("\n".join(out) + ("\n" if out else ""))


if __name__ == "__main__":
    main()
