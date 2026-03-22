import subprocess
import time
from pathlib import Path

# Use absolute path
stockfish_path = Path(__file__).parent / "engine/stockfish/src/stockfish.exe"
stockfish_path = str(stockfish_path.absolute())

print("Starting Stockfish...")
process = subprocess.Popen(
    [stockfish_path],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1
)

print("Sending uci command...")
process.stdin.write("uci\n")
process.stdin.flush()

# Read until uciok
print("Waiting for uciok...")
while True:
    line = process.stdout.readline()
    print(f"< {line.rstrip()}")
    if "uciok" in line:
        break

print("\nSending isready...")
process.stdin.write("isready\n")
process.stdin.flush()

# Read until readyok
while True:
    line = process.stdout.readline()
    print(f"< {line.rstrip()}")
    if "readyok" in line:
        break

print("\nSending position and eval_fc2...")
process.stdin.write("position startpos\n")
process.stdin.write("eval_fc2\n")
process.stdin.flush()

# Read output for a few lines
print("\nReading eval_fc2 output...")
found_start = False
found_end = False
for i in range(20):  # Read up to 20 lines
    line = process.stdout.readline()
    print(f"< {line.rstrip()}")
    if "FC2_INPUT_JSON_START" in line:
        found_start = True
    if "FC2_INPUT_JSON_END" in line:
        found_end = True
        break

print(f"\nFound JSON start: {found_start}")
print(f"Found JSON end: {found_end}")

print("\nSending quit...")
process.stdin.write("quit\n")
process.stdin.flush()

process.wait(timeout=5)
print("Done!")
