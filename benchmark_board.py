"""
Benchmark chess.Board() creation time
"""

import chess
import time
import numpy as np

# Sample FEN strings
fens = [
    "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",  # Starting position
    "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3",  # After 1.e4 e5 2.Nf3 Nc6
    "rnbqkb1r/ppp2ppp/4pn2/3p4/2PP4/2N2N2/PP2PPPP/R1BQKB1R b KQkq - 0 4",  # Queen's Gambit
]

# Test 1: Single Board creation
print("=== Test 1: Single Board Creation ===")
for fen in fens:
    start = time.perf_counter()
    board = chess.Board(fen)
    end = time.perf_counter()
    print(f"Time: {(end - start) * 1000:.4f} ms")

# Test 2: 1000 Board creations
print("\n=== Test 2: 1000 Board Creations ===")
fen = fens[0]
start = time.perf_counter()
for _ in range(1000):
    board = chess.Board(fen)
end = time.perf_counter()
total_time = end - start
avg_time = total_time / 1000
print(f"Total time: {total_time:.4f} seconds")
print(f"Average time per Board: {avg_time * 1000:.4f} ms")
print(f"Boards per second: {1000 / total_time:.2f}")

# Test 3: Reusing vs Creating
print("\n=== Test 3: Reusing Board vs Creating New ===")
fen = fens[0]

# Creating new board each time
start = time.perf_counter()
for _ in range(1000):
    board = chess.Board(fen)
    piece = board.piece_at(chess.E4)
end = time.perf_counter()
time_create = end - start

# Reusing board
board = chess.Board(fen)
start = time.perf_counter()
for _ in range(1000):
    piece = board.piece_at(chess.E4)
end = time.perf_counter()
time_reuse = end - start

print(f"Creating new Board: {time_create:.4f} seconds")
print(f"Reusing Board: {time_reuse:.4f} seconds")
print(f"Speedup: {time_create / time_reuse:.2f}x")

# Test 4: Estimate for vectorization.py
print("\n=== Test 4: Estimate for vectorization.py ===")
boards_per_fen = 500  # Estimated from analysis
num_fens = 100000  # Example: 100k FENs

total_boards = boards_per_fen * num_fens
estimated_time = total_boards * avg_time
estimated_hours = estimated_time / 3600

print(f"Estimated Board creations per FEN: {boards_per_fen}")
print(f"Total FENs: {num_fens:,}")
print(f"Total Board creations: {total_boards:,}")
print(f"Estimated time: {estimated_hours:.2f} hours ({estimated_hours/24:.2f} days)")

# With caching (1 board per FEN)
cached_time = num_fens * avg_time / 3600
print(f"\nWith caching (1 Board per FEN): {cached_time:.2f} hours ({cached_time/60:.2f} minutes)")
print(f"Speedup: {estimated_hours / cached_time:.0f}x")
