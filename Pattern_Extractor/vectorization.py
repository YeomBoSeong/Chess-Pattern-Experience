"""
FEN to Vector conversion for Chess Pattern Analysis

Vector format:
- Position (12x64 = 768): Piece positions by type and color
- Attacks (12x64 = 768): Squares attacked by each piece type
- Attack/Defense relations (12x12 = 144): Piece-to-piece attack/defense
- Traditional evaluation values: From traditional_evaluation.py functions

Always from white's perspective.
"""

import chess
import numpy as np
import traditional_evaluation as te
from tqdm import tqdm
from pathlib import Path
from multiprocessing import Pool
import parmap

def fen_to_vector(idx_and_fen):
    """
    Convert FEN position to feature vector.

    Args:
        fen: FEN string

    Returns:
        numpy array of features (always from white's perspective)
    """

    idx, fen = idx_and_fen
    board = chess.Board(fen)

    # Always convert to white's perspective
    if board.turn == chess.BLACK:
        # Flip board to white's perspective
        fen = te.colorflip(fen)
        board = chess.Board(fen)

    # Initialize feature vector components
    position_features = []
    attack_features = []
    relation_features = []
    eval_features = []

    # 1. POSITION FEATURES (12x64 = 768)
    # Order: White (P,N,B,R,Q,K), Black (p,n,b,r,q,k)
    piece_types = [
        (chess.PAWN, chess.WHITE),
        (chess.KNIGHT, chess.WHITE),
        (chess.BISHOP, chess.WHITE),
        (chess.ROOK, chess.WHITE),
        (chess.QUEEN, chess.WHITE),
        (chess.KING, chess.WHITE),
        (chess.PAWN, chess.BLACK),
        (chess.KNIGHT, chess.BLACK),
        (chess.BISHOP, chess.BLACK),
        (chess.ROOK, chess.BLACK),
        (chess.QUEEN, chess.BLACK),
        (chess.KING, chess.BLACK),
    ]

    for piece_type, color in piece_types:
        bitboard = [0] * 64
        pieces = board.pieces(piece_type, color)
        for square in pieces:
            bitboard[square] = 1
        position_features.extend(bitboard)

    # 2. ATTACK FEATURES (12x64 = 768)
    # Squares attacked by each piece type
    for piece_type, color in piece_types:
        attack_bitboard = [0] * 64
        pieces = board.pieces(piece_type, color)

        for piece_square in pieces:
            # Get attacks from this piece
            if piece_type == chess.PAWN:
                # Pawn attacks (not moves)
                attacks = board.attacks_mask(piece_square)
            else:
                attacks = board.attacks_mask(piece_square)

            # Mark attacked squares
            for square in range(64):
                if attacks & chess.BB_SQUARES[square]:
                    attack_bitboard[square] = 1

        attack_features.extend(attack_bitboard)

    # 3. ATTACK/DEFENSE RELATION FEATURES (12x12 = 144)
    # For each piece type: attacks on enemy pieces (6) + defends own pieces (6)
    piece_indices = {
        (chess.PAWN, chess.WHITE): 0,
        (chess.KNIGHT, chess.WHITE): 1,
        (chess.BISHOP, chess.WHITE): 2,
        (chess.ROOK, chess.WHITE): 3,
        (chess.QUEEN, chess.WHITE): 4,
        (chess.KING, chess.WHITE): 5,
        (chess.PAWN, chess.BLACK): 6,
        (chess.KNIGHT, chess.BLACK): 7,
        (chess.BISHOP, chess.BLACK): 8,
        (chess.ROOK, chess.BLACK): 9,
        (chess.QUEEN, chess.BLACK): 10,
        (chess.KING, chess.BLACK): 11,
    }

    # Initialize 12x12 relation matrix (flattened to 144)
    relation_matrix = np.zeros((12, 12))

    # For each piece, count attacks/defenses on other piece types
    for attacker_type, attacker_color in piece_types:
        attacker_idx = piece_indices[(attacker_type, attacker_color)]
        attackers = board.pieces(attacker_type, attacker_color)

        for attacker_square in attackers:
            attacks = board.attacks_mask(attacker_square)

            # Check what this piece attacks/defends
            for target_square in range(64):
                if not (attacks & chess.BB_SQUARES[target_square]):
                    continue

                target_piece = board.piece_at(target_square)
                if target_piece is None:
                    continue

                target_idx = piece_indices[(target_piece.piece_type, target_piece.color)]

                # Increment relation count
                relation_matrix[attacker_idx, target_idx] += 1

    relation_features = relation_matrix.flatten().tolist()

    # 4. TRADITIONAL EVALUATION FEATURES
    # Extract each component from middle game and end game evaluations

    eval_features = []

    # Cache colorflip result to avoid repeated computation
    flipped_fen = te.colorflip(fen)

    # Middlegame components (white - black perspective)
    try:
        # piece_value_mg
        eval_features.append(te.piece_value_mg(fen) - te.piece_value_mg(flipped_fen))

        # psqt_mg
        eval_features.append(te.psqt_mg(fen) - te.psqt_mg(flipped_fen))

        # imbalance_total (already computes difference)
        eval_features.append(te.imbalance_total(fen))

        # pawns_mg
        eval_features.append(te.pawns_mg(fen) - te.pawns_mg(flipped_fen))

        # pieces_mg
        eval_features.append(te.pieces_mg(fen) - te.pieces_mg(flipped_fen))

        # mobility_mg
        eval_features.append(te.mobility_mg(fen) - te.mobility_mg(flipped_fen))

        # threats_mg
        eval_features.append(te.threats_mg(fen) - te.threats_mg(flipped_fen))

        # passed_mg
        eval_features.append(te.passed_mg(fen) - te.passed_mg(flipped_fen))

        # space
        eval_features.append(te.space(fen) - te.space(flipped_fen))

        # king_mg
        eval_features.append(te.king_mg(fen) - te.king_mg(flipped_fen))

        # winnable_total_mg (computed with current eval)
        mg_eval = sum(eval_features)
        eval_features.append(te.winnable_total_mg(fen, mg_eval))

    except Exception as e:
        print(f"Warning: Error computing MG features: {e}")
        eval_features.extend([0] * 11)  # Add zeros if error

    # Endgame components
    try:
        # piece_value_eg
        eval_features.append(te.piece_value_eg(fen) - te.piece_value_eg(flipped_fen))

        # psqt_eg
        eval_features.append(te.psqt_eg(fen) - te.psqt_eg(flipped_fen))

        # imbalance_total (same as MG, already added)
        # (skip to avoid duplication)

        # pawns_eg
        eval_features.append(te.pawns_eg(fen) - te.pawns_eg(flipped_fen))

        # pieces_eg
        eval_features.append(te.pieces_eg(fen) - te.pieces_eg(flipped_fen))

        # mobility_eg
        eval_features.append(te.mobility_eg(fen) - te.mobility_eg(flipped_fen))

        # threats_eg
        eval_features.append(te.threats_eg(fen) - te.threats_eg(flipped_fen))

        # passed_eg
        eval_features.append(te.passed_eg(fen) - te.passed_eg(flipped_fen))

        # king_eg
        eval_features.append(te.king_eg(fen) - te.king_eg(flipped_fen))

        # winnable_total_eg
        eg_eval = sum(eval_features[-8:])  # Last 8 EG features
        eval_features.append(te.winnable_total_eg(fen, eg_eval))

    except Exception as e:
        print(f"Warning: Error computing EG features: {e}")
        eval_features.extend([0] * 9)  # Add zeros if error

    # Combine all features
    vector = np.array(
        position_features +     # 768
        attack_features +       # 768
        relation_features +     # 144
        eval_features,          # 20 (11 MG + 9 EG)
        dtype=np.float32
    )

    # Clear board cache to free memory
    te.clear_board_cache()

    return (idx,vector)


if __name__ == "__main__":
    # Set paths
    project_root = Path(__file__).parent.parent
    results_dir = project_root / "Position_Classification" / "results"
    output_txt_file = project_root / "Pattern_Extractor" / "result.txt"

    # Get txt files path
    txt_files = []
    for i in range(1, 33):
        txt_files.append(results_dir / f"{i}.txt")

    # Get All FENs (file_index, FEN)
    FENs = []
    FEN_counts = [0] * 32
    for txt_file in txt_files:
        txt_file_index = int(txt_file.stem)
        file = open(txt_file,'r')
        for line in file:
            fen = line.strip()
            FENs.append((txt_file_index, fen))
            FEN_counts[txt_file_index-1] += 1

    # Multiprocessing and Calculating mean
    sum_vecs = [np.zeros(1700) for i in range(32)]

    with Pool(processes=16) as pool:
        for idx, vec in tqdm(pool.imap(fen_to_vector, FENs), total=len(FENs)):
            sum_vecs[idx-1] += vec

    # Calculate mean
    for i in range(32):
        sum_vecs[i] = sum_vecs[i] / FEN_counts[i]

    # 출력
    with open(output_txt_file, 'w') as f:
        for vec in sum_vecs:
            f.write(' '.join(map(str, vec)) + '\n')
