import zstandard as zstd
import chess.pgn
import io
import sys
import os
from pathlib import Path

def extract_fens_from_pgn(pgn_zst_path, output_path, target_move=25, max_games=1000000):
    """
    Extract FEN position after White's 25th move from each game in a compressed PGN file.

    Args:
        pgn_zst_path: Path to the .pgn.zst file
        output_path: Path to output .txt file
        target_move: Move number to extract (default: 25, White's turn)
        max_games: Maximum number of games to process (default: 1,000,000)
    """
    # Clear output file before starting
    print(f"Clearing output file: {output_path}")
    with open(output_path, 'w') as f:
        pass  # This empties the file

    print(f"Opening {pgn_zst_path}...")
    print(f"Extracting FEN from move {target_move} (White's turn)")
    print(f"Processing up to {max_games:,} games")
    print(f"Output will be saved to {output_path}")
    print("-" * 60)

    games_processed = 0
    games_skipped = 0
    total_fens = 0

    # Get compressed file size for progress tracking
    file_size = os.path.getsize(pgn_zst_path)
    file_size_mb = file_size / (1024 * 1024)
    print(f"Compressed file size: {file_size_mb:.2f} MB")
    print("-" * 60)

    try:
        with open(pgn_zst_path, 'rb') as compressed_file:
            # Create decompressor
            dctx = zstd.ZstdDecompressor()

            # Open output file
            with open(output_path, 'w') as output_file:
                # Stream decompression
                with dctx.stream_reader(compressed_file) as reader:
                    # Wrap in text mode
                    text_stream = io.TextIOWrapper(reader, encoding='utf-8')

                    while True:
                        try:
                            # Check if we've reached the maximum number of games
                            if games_processed >= max_games:
                                print(f"\nReached maximum of {max_games:,} games. Stopping...")
                                break

                            # Parse one game at a time
                            game = chess.pgn.read_game(text_stream)

                            if game is None:
                                break

                            # Get the mainline moves
                            board = game.board()
                            move_count = 0

                            # Check if game has enough moves
                            total_moves = sum(1 for _ in game.mainline_moves())

                            if total_moves < target_move:
                                games_skipped += 1
                                continue

                            # Replay the game and extract FEN at target move
                            for move in game.mainline_moves():
                                board.push(move)
                                move_count += 1

                                # Extract FEN at target move (White's turn)
                                if move_count == target_move:
                                    fen = board.fen()
                                    output_file.write(fen + '\n')
                                    total_fens += 1
                                    break  # No need to continue after target move

                            games_processed += 1

                            # Progress update every 10,000 games
                            if games_processed % 10000 == 0:
                                progress_pct = (games_processed / max_games) * 100
                                print(f"Progress: {progress_pct:.2f}% | Processed: {games_processed:,} games | FENs extracted: {total_fens:,} | Skipped: {games_skipped:,}")

                        except Exception as e:
                            print(f"Error processing game {games_processed + games_skipped + 1}: {e}")
                            continue

    except KeyboardInterrupt:
        print("\n\nInterrupted by user!")
        print(f"Processed {games_processed} games before interruption")

    except Exception as e:
        print(f"\nError: {e}")
        return False

    print("-" * 60)
    print(f"Extraction complete! (100.00%)")
    print(f"Total games processed: {games_processed:,}")
    print(f"Total games skipped: {games_skipped:,} (less than {target_move} moves)")
    print(f"Total FENs extracted: {total_fens:,}")
    print(f"Output saved to: {output_path}")

    return True

if __name__ == "__main__":
    # Set paths
    project_root = Path(__file__).parent.parent
    pgn_file = project_root / "dataset" / "lichess_db_standard_rated_2025-10.pgn.zst"
    output_file = project_root / "Position_Classification" / "fen.txt"

    # Check if input file exists
    if not pgn_file.exists():
        print(f"Error: PGN file not found at {pgn_file}")
        sys.exit(1)

    # Run extraction
    success = extract_fens_from_pgn(
        pgn_zst_path=pgn_file,
        output_path=output_file,
        target_move=25,
        max_games=1000000
    )

    if success:
        print("\nDone!")
    else:
        print("\nFailed!")
        sys.exit(1)
