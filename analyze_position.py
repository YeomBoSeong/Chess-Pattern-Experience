import subprocess
from pathlib import Path

# Stockfish path
stockfish_path = Path(__file__).parent / "engine/stockfish/stockfish-windows-x86-64-avx2.exe"

# FEN of the position from the image
fen = "r2q1rk1/p1p2p2/1p5p/2nP2p1/2BBRnP1/1Q3P2/PP5P/4R1K1 w - - 3 25"

print("Starting Stockfish analysis...")
print(f"Position: {fen}\n")

process = subprocess.Popen(
    [str(stockfish_path)],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1
)

# Initialize UCI
process.stdin.write("uci\n")
process.stdin.flush()

# Wait for uciok
while True:
    line = process.stdout.readline()
    if "uciok" in line:
        break

# Set position
process.stdin.write(f"position fen {fen}\n")
process.stdin.write("go depth 20\n")
process.stdin.flush()

print("Analyzing (depth 20)...\n")

best_pv = None
best_score = None
best_depth = 0

# Read analysis output
while True:
    line = process.stdout.readline().strip()

    if line.startswith("info"):
        # Parse the info line
        if " pv " in line and "depth" in line:
            parts = line.split()
            try:
                depth_idx = parts.index("depth")
                depth = int(parts[depth_idx + 1])

                score_idx = parts.index("score")
                score_type = parts[score_idx + 1]  # "cp" or "mate"
                score_value = parts[score_idx + 2]

                pv_idx = parts.index("pv")
                pv_moves = parts[pv_idx + 1:]

                # Get seldepth if available
                seldepth = None
                if "seldepth" in parts:
                    seldepth_idx = parts.index("seldepth")
                    seldepth = int(parts[seldepth_idx + 1])

                # Show depth progress
                if depth >= best_depth:
                    best_depth = depth
                    best_pv = pv_moves
                    best_score = (score_type, score_value)

                    if score_type == "cp":
                        eval_str = f"{int(score_value)/100:+.2f}"
                    else:
                        eval_str = f"Mate in {score_value}"

                    seldepth_str = f" (sel:{seldepth})" if seldepth else ""
                    print(f"Depth {depth:2d}{seldepth_str}: {eval_str:>8s}  |  {' '.join(pv_moves[:10])}")
            except (ValueError, IndexError):
                pass

    if line.startswith("bestmove"):
        break

print("\n" + "="*70)
print("FINAL ANALYSIS:")
print("="*70)

if best_score:
    score_type, score_value = best_score
    if score_type == "cp":
        print(f"Evaluation: {int(score_value)/100:+.2f}")
    else:
        print(f"Evaluation: Mate in {score_value}")

if best_pv:
    print(f"\nPrincipal Variation (최선 수순):")
    print(" ".join(best_pv))

    print(f"\n수순 해석:")
    for i, move in enumerate(best_pv[:15], 1):  # Show first 15 moves
        player = "백" if i % 2 == 1 else "흑"
        move_num = (i + 1) // 2
        print(f"{move_num}.{player}: {move}")

process.stdin.write("quit\n")
process.stdin.flush()
process.wait(timeout=5)

print("\nDone!")
