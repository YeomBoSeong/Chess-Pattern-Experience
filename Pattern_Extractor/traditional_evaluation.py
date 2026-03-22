"""
Stockfish Traditional Evaluation Function (Hand-Crafted Evaluation - HCE)

Based on the Stockfish Evaluation Guide:
https://hxim.github.io/Stockfish-Evaluation-Guide/
"""

import chess

# Global board cache for performance optimization
_board_cache = {}

def get_board(pos):
    """
    Get or create cached board object.

    Args:
        pos: FEN string

    Returns:
        chess.Board object (cached)
    """
    if pos not in _board_cache:
        _board_cache[pos] = chess.Board(pos)
    return _board_cache[pos]

def clear_board_cache():
    """Clear the board cache to free memory."""
    _board_cache.clear()


def board_piece(pos, file, rank):
    """
    Get piece character at position.

    Args:
        pos: FEN string
        file: File (0-7)
        rank: Rank (0-7)

    Returns:
        Piece character (uppercase for white, lowercase for black, 'X' for empty or out of bounds)
    """
    # Check bounds
    if not (0 <= file < 8 and 0 <= rank < 8):
        return 'X'

    board = get_board(pos)
    square = chess.square(file, rank)
    piece = board.piece_at(square)

    if piece is None:
        return 'X'

    return piece.symbol()  # Returns uppercase for white, lowercase for black


def bishop_count(pos, square=None):
    """
    Count bishops.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        Bishop count
    """
    if square is None:
        return sum_squares(pos, bishop_count)

    board = get_board(pos)
    piece = board.piece_at(square)

    if piece and piece.symbol().upper() == 'B':
        return 1
    return 0


def bishop_pair(pos, square=None):
    """
    Bishop pair bonus.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to get total bonus

    Returns:
        Bishop pair bonus
    """
    if bishop_count(pos) < 2:
        return 0

    if square is None:
        return 1438

    board = get_board(pos)
    piece = board.piece_at(square)

    if piece and piece.symbol().upper() == 'B':
        return 1
    return 0


def imbalance(pos, square=None):
    """
    Material imbalance evaluation.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        Imbalance score
    """
    if square is None:
        return sum_squares(pos, imbalance)

    # Imbalance tables
    qo = [[0], [40,38], [32,255,-62], [0,104,4,0], [-26,-2,47,105,-208], [-189,24,117,133,-134,-6]]
    qt = [[0], [36,0], [9,63,0], [59,65,42,0], [46,39,24,-24,0], [97,100,-42,137,268,0]]

    # Get piece at square
    board = get_board(pos)
    file = chess.square_file(square)
    rank = chess.square_rank(square)
    piece_char = board_piece(pos, file, rank)

    piece_types = "XPNBRQxpnbrq"
    if piece_char not in piece_types:
        return 0

    j = piece_types.index(piece_char)
    if j < 0 or j > 5:
        return 0

    bishop = [0, 0]  # [black bishops, white bishops]
    v = 0

    # Count all pieces and calculate imbalance
    for x in range(8):
        for y in range(8):
            i_char = board_piece(pos, x, y)
            if i_char not in piece_types:
                continue

            i = piece_types.index(i_char)
            if i < 0:
                continue

            # Count bishops
            if i == 9:  # black bishop 'b'
                bishop[0] += 1
            if i == 3:  # white bishop 'B'
                bishop[1] += 1

            # Calculate imbalance
            if i % 6 > j:
                continue

            if i > 5:  # Black piece
                v += qt[j][i - 6]
            else:  # White piece
                v += qo[j][i]

    # Bishop pair bonus
    if bishop[0] > 1:
        v += qt[j][0]
    if bishop[1] > 1:
        v += qo[j][0]

    return v


def imbalance_total(pos, square=None):
    """
    Total material imbalance.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None

    Returns:
        Total imbalance score
    """
    v = 0
    v += imbalance(pos) - imbalance(colorflip(pos))
    v += bishop_pair(pos) - bishop_pair(colorflip(pos))
    return int(v / 16)


def doubled(pos, square=None):
    """
    Check if pawn is doubled.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        1 if pawn is doubled, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, doubled)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    if board_piece(pos, file, rank) != 'P':
        return 0

    # Check if there's a pawn directly above
    if rank + 1 < 8 and board_piece(pos, file, rank + 1) != 'P':
        return 0

    # Check if pawns on diagonal above are present (if so, not doubled)
    if rank + 1 < 8:
        if file - 1 >= 0 and board_piece(pos, file - 1, rank + 1) == 'P':
            return 0
        if file + 1 < 8 and board_piece(pos, file + 1, rank + 1) == 'P':
            return 0

    return 1


def backward(pos, square=None):
    """
    Check if pawn is backward.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        1 if pawn is backward, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, backward)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    if board_piece(pos, file, rank) != 'P':
        return 0

    # Check if there are any friendly pawns on adjacent files ahead
    for y in range(rank, 8):
        if file - 1 >= 0 and board_piece(pos, file - 1, y) == 'P':
            return 0
        if file + 1 < 8 and board_piece(pos, file + 1, y) == 'P':
            return 0

    # Check if enemy pawns are attacking from behind
    if rank - 2 >= 0:
        if file - 1 >= 0 and board_piece(pos, file - 1, rank - 2) == 'p':
            return 1
        if file + 1 < 8 and board_piece(pos, file + 1, rank - 2) == 'p':
            return 1

    if rank - 1 >= 0 and board_piece(pos, file, rank - 1) == 'p':
        return 1

    return 0


def pawn_attacks_span(pos, square):
    """
    Check if enemy pawn can attack the square (considering pawn spans).

    Compute additional span if pawn is not backward nor blocked.

    Args:
        pos: FEN string (from white's perspective)
        square: Square index (0-63)

    Returns:
        1 if enemy pawn attacks the square, 0 otherwise
    """
    file = chess.square_file(square)
    rank = chess.square_rank(square)

    # Flip position to get enemy perspective
    pos2 = colorflip(pos)

    # Check ranks below the square (enemy pawn territory)
    for y in range(rank):
        # Check left diagonal
        if file - 1 >= 0:
            if board_piece(pos, file - 1, y) == 'p':
                # Pawn is directly attacking (one rank below)
                if y == rank - 1:
                    return 1
                # Or pawn can advance and isn't backward
                elif (board_piece(pos, file - 1, y + 1) != 'P' and
                      not backward(pos2, chess.square(file - 1, 7 - y))):
                    return 1

        # Check right diagonal
        if file + 1 < 8:
            if board_piece(pos, file + 1, y) == 'p':
                # Pawn is directly attacking (one rank below)
                if y == rank - 1:
                    return 1
                # Or pawn can advance and isn't backward
                elif (board_piece(pos, file + 1, y + 1) != 'P' and
                      not backward(pos2, chess.square(file + 1, 7 - y))):
                    return 1

    return 0


def doubled_isolated(pos, square=None):
    """
    Check if pawn is both doubled and isolated.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        1 if pawn is doubled and isolated, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, doubled_isolated)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    if board_piece(pos, file, rank) != 'P':
        return 0

    if isolated(pos, square):
        obe = 0  # Own pawns Behind on same file
        eop = 0  # Enemy pawns On Path
        ene = 0  # Enemy Neighbors

        for y in range(8):
            # Count own pawns above on same file
            if y > rank and board_piece(pos, file, y) == 'P':
                obe += 1

            # Count enemy pawns below on same file
            if y < rank and board_piece(pos, file, y) == 'p':
                eop += 1

            # Count enemy pawns on adjacent files
            if file - 1 >= 0 and board_piece(pos, file - 1, y) == 'p':
                ene += 1
            if file + 1 < 8 and board_piece(pos, file + 1, y) == 'p':
                ene += 1

        if obe > 0 and ene == 0 and eop > 0:
            return 1

    return 0


def isolated(pos, square=None):
    """
    Check if pawn is isolated.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        1 if pawn is isolated, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, isolated)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    if board_piece(pos, file, rank) != 'P':
        return 0

    # Check if there are any friendly pawns on adjacent files
    for y in range(8):
        if file - 1 >= 0 and board_piece(pos, file - 1, y) == 'P':
            return 0
        if file + 1 < 8 and board_piece(pos, file + 1, y) == 'P':
            return 0

    return 1


def supported(pos, square=None):
    """
    Check if pawn is supported by friendly pawns behind it.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        Number of supporting pawns (0, 1, or 2)
    """
    if square is None:
        return sum_squares(pos, supported)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    if board_piece(pos, file, rank) != 'P':
        return 0

    count = 0
    # Check diagonal behind (rank + 1 because we're looking behind from white's perspective)
    if rank + 1 < 8:
        if file - 1 >= 0 and board_piece(pos, file - 1, rank + 1) == 'P':
            count += 1
        if file + 1 < 8 and board_piece(pos, file + 1, rank + 1) == 'P':
            count += 1

    return count


def phalanx(pos, square=None):
    """
    Check if pawn is in phalanx (side by side with friendly pawn).

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        1 if pawn is in phalanx, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, phalanx)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    if board_piece(pos, file, rank) != 'P':
        return 0

    # Check if there are friendly pawns on the same rank
    if file - 1 >= 0 and board_piece(pos, file - 1, rank) == 'P':
        return 1
    if file + 1 < 8 and board_piece(pos, file + 1, rank) == 'P':
        return 1

    return 0


def connected(pos, square=None):
    """
    Check if pawn is connected (supported or in phalanx).

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        1 if pawn is connected, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, connected)

    if supported(pos, square) or phalanx(pos, square):
        return 1
    return 0


def opposed(pos, square=None):
    """
    Check if pawn is opposed by enemy pawn on same file.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        1 if pawn is opposed, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, opposed)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    if board_piece(pos, file, rank) != 'P':
        return 0

    # Check if there are enemy pawns ahead (lower ranks)
    for y in range(0, rank):
        if board_piece(pos, file, y) == 'p':
            return 1

    return 0


def rank(pos, square=None):
    """
    Get rank of square (1-8).

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        Rank (1-8)
    """
    if square is None:
        return sum_squares(pos, rank)

    square_rank = chess.square_rank(square)
    return 8 - square_rank


def file(pos, square=None):
    """
    Get file of square (1-8).

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        File (1-8, where a=1, b=2, ..., h=8)
    """
    if square is None:
        return sum_squares(pos, file)

    square_file = chess.square_file(square)
    return square_file + 1  # Convert from 0-indexed to 1-indexed


def connected_bonus(pos, square=None):
    """
    Calculate bonus for connected pawns.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        Connected pawn bonus
    """
    if square is None:
        return sum_squares(pos, connected_bonus)

    if not connected(pos, square):
        return 0

    seed = [0, 7, 8, 12, 29, 48, 86]

    op = opposed(pos, square)
    ph = phalanx(pos, square)
    su = supported(pos, square)

    file = chess.square_file(square)
    square_rank = chess.square_rank(square)

    # Check if blocked by enemy pawn in front
    bl = 1 if (square_rank - 1 >= 0 and board_piece(pos, file, square_rank - 1) == 'p') else 0

    r = rank(pos, square)

    if r < 2 or r > 7:
        return 0

    return seed[r - 1] * (2 + ph - op) + 21 * su


def weak_unopposed_pawn(pos, square=None):
    """
    Check if pawn is weak and unopposed.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        1 if pawn is weak and unopposed, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, weak_unopposed_pawn)

    if opposed(pos, square):
        return 0

    v = 0
    if isolated(pos, square):
        v += 1
    elif backward(pos, square):
        v += 1

    return v


def blocked(pos, square=None):
    """
    Check if pawn is blocked.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        0 if not blocked, 2 if blocked on 6th rank, 1 if blocked on 5th rank
    """
    if square is None:
        return sum_squares(pos, blocked)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    if board_piece(pos, file, rank) != 'P':
        return 0

    # Only check pawns on rank 5 and 6 (chess.square_rank = 4 and 5)
    if rank not in [4, 5]:
        return 0

    # Check if blocked by enemy pawn directly in front
    if rank + 1 < 8 and board_piece(pos, file, rank + 1) == 'p':
        return rank - 3  # rank 5 -> 2, rank 4 -> 1

    return 0


def pawns_mg(pos, square=None):
    """
    Pawn evaluation in middlegame.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        Pawn evaluation score (middlegame)
    """
    if square is None:
        return sum_squares(pos, pawns_mg)

    v = 0

    if doubled_isolated(pos, square):
        v -= 11
    elif isolated(pos, square):
        v -= 5
    elif backward(pos, square):
        v -= 9

    v -= doubled(pos, square) * 11

    if connected(pos, square):
        v += connected_bonus(pos, square)

    v -= 13 * weak_unopposed_pawn(pos, square)

    blocked_value = blocked(pos, square)
    blocked_penalty = [0, -11, -3]
    if 0 <= blocked_value < len(blocked_penalty):
        v += blocked_penalty[blocked_value]

    return v


def piece_value_bonus(pos, square=None, mg=True):
    """
    Piece value bonus.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares
        mg: True for middlegame, False for endgame

    Returns:
        Piece value bonus
    """
    if square is None:
        return sum_squares(pos, lambda p, s: piece_value_bonus(p, s, mg))

    # Middlegame and endgame piece values
    if mg:
        a = [124, 781, 825, 1276, 2538]  # P, N, B, R, Q (middlegame)
    else:
        a = [206, 854, 915, 1380, 2682]  # P, N, B, R, Q (endgame)

    # Get piece at square
    board = get_board(pos)
    piece = board.piece_at(square)

    if piece is None:
        return 0

    # Get piece type (only for white pieces, we'll handle color separately)
    piece_char = piece.symbol().upper()
    piece_types = "PNBRQ"

    if piece_char in piece_types:
        i = piece_types.index(piece_char)
        return a[i]

    return 0


def psqt_bonus(pos, square=None, mg=True):
    """
    Piece-square table bonus.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares
        mg: True for middlegame, False for endgame

    Returns:
        PSQT bonus
    """
    if square is None:
        return sum_squares(pos, lambda p, s: psqt_bonus(p, s, mg))

    # Bonus tables for N, B, R, Q, K (not pawn)
    if mg:
        bonus = [
            # Knight
            [[-175,-92,-74,-73],[-77,-41,-27,-15],[-61,-17,6,12],[-35,8,40,49],[-34,13,44,51],[-9,22,58,53],[-67,-27,4,37],[-201,-83,-56,-26]],
            # Bishop
            [[-53,-5,-8,-23],[-15,8,19,4],[-7,21,-5,17],[-5,11,25,39],[-12,29,22,31],[-16,6,1,11],[-17,-14,5,0],[-48,1,-14,-23]],
            # Rook
            [[-31,-20,-14,-5],[-21,-13,-8,6],[-25,-11,-1,3],[-13,-5,-4,-6],[-27,-15,-4,3],[-22,-2,6,12],[-2,12,16,18],[-17,-19,-1,9]],
            # Queen
            [[3,-5,-5,4],[-3,5,8,12],[-3,6,13,7],[4,5,9,8],[0,14,12,5],[-4,10,6,8],[-5,6,10,8],[-2,-2,1,-2]],
            # King
            [[271,327,271,198],[278,303,234,179],[195,258,169,120],[164,190,138,98],[154,179,105,70],[123,145,81,31],[88,120,65,33],[59,89,45,-1]]
        ]
    else:
        bonus = [
            # Knight
            [[-96,-65,-49,-21],[-67,-54,-18,8],[-40,-27,-8,29],[-35,-2,13,28],[-45,-16,9,39],[-51,-44,-16,17],[-69,-50,-51,12],[-100,-88,-56,-17]],
            # Bishop
            [[-57,-30,-37,-12],[-37,-13,-17,1],[-16,-1,-2,10],[-20,-6,0,17],[-17,-1,-14,15],[-30,6,4,6],[-31,-20,-1,1],[-46,-42,-37,-24]],
            # Rook
            [[-9,-13,-10,-9],[-12,-9,-1,-2],[6,-8,-2,-6],[-6,1,-9,7],[-5,8,7,-6],[6,1,-7,10],[4,5,20,-5],[18,0,19,13]],
            # Queen
            [[-69,-57,-47,-26],[-55,-31,-22,-4],[-39,-18,-9,3],[-23,-3,13,24],[-29,-6,9,21],[-38,-18,-12,1],[-50,-27,-24,-8],[-75,-52,-43,-36]],
            # King
            [[1,45,85,76],[53,100,133,135],[88,130,169,175],[103,156,172,172],[96,166,199,199],[92,172,184,191],[47,121,116,131],[11,59,73,78]]
        ]

    # Pawn bonus tables
    if mg:
        pbonus = [
            [0,0,0,0,0,0,0,0],
            [3,3,10,19,16,19,7,-5],
            [-9,-15,11,15,32,22,5,-22],
            [-4,-23,6,20,40,17,4,-8],
            [13,0,-13,1,11,-2,-13,5],
            [5,-12,-7,22,-8,-5,-15,-8],
            [-7,7,-3,-13,5,-16,10,-8],
            [0,0,0,0,0,0,0,0]
        ]
    else:
        pbonus = [
            [0,0,0,0,0,0,0,0],
            [-10,-6,10,0,14,7,-5,-19],
            [-10,-10,-10,4,4,3,-6,-4],
            [6,-2,-8,-4,-13,-12,-10,-9],
            [10,5,4,-5,-5,-5,14,9],
            [28,20,21,28,30,7,6,13],
            [0,-11,12,21,25,19,4,7],
            [0,0,0,0,0,0,0,0]
        ]

    # Get piece at square
    board = get_board(pos)
    piece = board.piece_at(square)

    if piece is None:
        return 0

    # Get file and rank
    file = chess.square_file(square)  # 0-7 (a-h)
    rank = chess.square_rank(square)  # 0-7 (1-8)

    # Get piece type
    piece_char = piece.symbol().upper()
    piece_types = "PNBRQK"

    if piece_char not in piece_types:
        return 0

    i = piece_types.index(piece_char)

    # Pawn
    if i == 0:
        return pbonus[7 - rank][file]
    # Other pieces (N, B, R, Q, K)
    else:
        return bonus[i - 1][7 - rank][min(file, 7 - file)]


def psqt_mg(pos, square=None):
    """
    Piece-square table bonus in middlegame.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        PSQT bonus (middlegame)
    """
    if square is None:
        return sum_squares(pos, psqt_mg)
    return psqt_bonus(pos, square, True)


def piece_value_mg(pos, square=None):
    """
    Piece value in middlegame.

    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares

    Returns:
        Piece value score
    """
    if square is None:
        return sum_squares(pos, piece_value_mg)
    return piece_value_bonus(pos, square, True)


def middle_game_evaluation(pos, nowinnable=False):
    """
    Middle game evaluation.

    Args:
        pos: FEN string
        nowinnable: If True, skip winnable adjustment

    Returns:
        Middlegame evaluation score
    """
    v = 0
    v += piece_value_mg(pos) - piece_value_mg(colorflip(pos))
    v += psqt_mg(pos) - psqt_mg(colorflip(pos))
    v += imbalance_total(pos)
    v += pawns_mg(pos) - pawns_mg(colorflip(pos))
    v += pieces_mg(pos) - pieces_mg(colorflip(pos))
    v += mobility_mg(pos) - mobility_mg(colorflip(pos))
    v += threats_mg(pos) - threats_mg(colorflip(pos))
    v += passed_mg(pos) - passed_mg(colorflip(pos))
    v += space(pos) - space(colorflip(pos))
    v += king_mg(pos) - king_mg(colorflip(pos))
    if not nowinnable:
        v += winnable_total_mg(pos, v)
    return v


def main_evaluation(pos):
    """
    Main evaluation function.

    Args:
        pos: FEN string

    Returns:
        Evaluation score in centipawns
    """
    mg = middle_game_evaluation(pos)
    eg = end_game_evaluation(pos)
    p = phase(pos)
    rule50_count = rule50(pos)

    # Apply scale factor to endgame
    eg = eg * scale_factor(pos, eg) // 64

    # Taper between middlegame and endgame
    # v = (mg * p + eg * (128 - p)) / 128
    v = (mg * p + (eg * (128 - p))) // 128

    # Align to grain size (16 centipawns)
    v = (v // 16) * 16

    # Add tempo bonus
    v += tempo(pos)

    # Apply rule50 adjustment
    v = (v * (100 - rule50_count) // 100)

    return v


# ============================================================================
# HELPER FUNCTIONS (필수 보조 함수들)
# ============================================================================

def colorflip(pos):
    """
    Flip the position (swap colors).

    Args:
        pos: FEN string

    Returns:
        FEN string with colors flipped
    """
    board = get_board(pos)

    # Create a new board with flipped colors
    flipped_board = chess.Board(None)
    flipped_board.clear()

    # Flip pieces
    for square in chess.SQUARES:
        piece = board.piece_at(square)
        if piece:
            # Flip the square vertically and swap colors
            flipped_square = chess.square_mirror(square)
            flipped_piece = chess.Piece(piece.piece_type, not piece.color)
            flipped_board.set_piece_at(flipped_square, flipped_piece)

    # Flip turn
    flipped_board.turn = not board.turn

    # Handle castling rights
    flipped_board.castling_rights = 0
    if board.has_kingside_castling_rights(chess.WHITE):
        flipped_board.castling_rights |= chess.BB_H8
    if board.has_queenside_castling_rights(chess.WHITE):
        flipped_board.castling_rights |= chess.BB_A8
    if board.has_kingside_castling_rights(chess.BLACK):
        flipped_board.castling_rights |= chess.BB_H1
    if board.has_queenside_castling_rights(chess.BLACK):
        flipped_board.castling_rights |= chess.BB_A1

    # Handle en passant
    if board.ep_square is not None:
        flipped_board.ep_square = chess.square_mirror(board.ep_square)

    # Copy move counters
    flipped_board.halfmove_clock = board.halfmove_clock
    flipped_board.fullmove_number = board.fullmove_number

    return flipped_board.fen()


def sum_squares(pos, func, *args):
    """
    Sum function values over all squares.

    Args:
        pos: FEN string
        func: Function to call for each square
        *args: Additional arguments to pass to func

    Returns:
        Sum of function values over all squares
    """
    total = 0
    for square in range(64):
        total += func(pos, square, *args)
    return total


def rule50(pos):
    """
    Get the rule50 counter (halfmove clock).

    Args:
        pos: FEN string

    Returns:
        Halfmove clock value
    """
    board = get_board(pos)
    return board.halfmove_clock


def tempo(pos):
    """
    Tempo bonus for the side to move.

    Args:
        pos: FEN string

    Returns:
        Tempo bonus
    """
    board = get_board(pos)
    # Tempo = 28 centipawns for the side to move
    return 28 if board.turn == chess.WHITE else -28


def phase(pos):
    """
    Calculate the game phase.

    Args:
        pos: FEN string

    Returns:
        Phase value (0-128)
    """
    midgame_limit = 15258
    endgame_limit = 3915

    npm = non_pawn_material(pos) + non_pawn_material(colorflip(pos))
    npm = max(endgame_limit, min(npm, midgame_limit))

    return int(((npm - endgame_limit) * 128) / (midgame_limit - endgame_limit))


def non_pawn_material(pos):
    """
    Calculate non-pawn material.

    Args:
        pos: FEN string

    Returns:
        Non-pawn material value
    """
    board = get_board(pos)
    value = 0

    # Knight = 781 (mg), Bishop = 825, Rook = 1276, Queen = 2538
    value += len(board.pieces(chess.KNIGHT, chess.WHITE)) * 781
    value += len(board.pieces(chess.BISHOP, chess.WHITE)) * 825
    value += len(board.pieces(chess.ROOK, chess.WHITE)) * 1276
    value += len(board.pieces(chess.QUEEN, chess.WHITE)) * 2538

    value += len(board.pieces(chess.KNIGHT, chess.BLACK)) * 781
    value += len(board.pieces(chess.BISHOP, chess.BLACK)) * 825
    value += len(board.pieces(chess.ROOK, chess.BLACK)) * 1276
    value += len(board.pieces(chess.QUEEN, chess.BLACK)) * 2538

    return value


def scale_factor(pos, eg=None):
    """
    Calculate the scale factor for endgame evaluation.

    Args:
        pos: FEN string
        eg: Endgame evaluation (optional)

    Returns:
        Scale factor (0-64, where 64 is normal)
    """
    # Simplified scale factor - always return 64 for now
    # Full implementation would check for drawish endgames
    return 64


# ============================================================================
# ENDGAME EVALUATION
# ============================================================================

def end_game_evaluation(pos, nowinnable=False):
    """
    End game evaluation.

    Args:
        pos: FEN string
        nowinnable: If True, skip winnable adjustment

    Returns:
        Endgame evaluation score
    """
    v = 0
    v += piece_value_eg(pos) - piece_value_eg(colorflip(pos))
    v += psqt_eg(pos) - psqt_eg(colorflip(pos))
    v += imbalance_total(pos)
    v += pawns_eg(pos) - pawns_eg(colorflip(pos))
    v += pieces_eg(pos) - pieces_eg(colorflip(pos))
    v += mobility_eg(pos) - mobility_eg(colorflip(pos))
    v += threats_eg(pos) - threats_eg(colorflip(pos))
    v += passed_eg(pos) - passed_eg(colorflip(pos))
    v += king_eg(pos) - king_eg(colorflip(pos))
    if not nowinnable:
        v += winnable_total_eg(pos, v)
    return v


def piece_value_eg(pos, square=None):
    """Piece value in endgame."""
    if square is None:
        return sum_squares(pos, piece_value_eg)
    return piece_value_bonus(pos, square, False)


def psqt_eg(pos, square=None):
    """PSQT bonus in endgame."""
    if square is None:
        return sum_squares(pos, psqt_eg)
    return psqt_bonus(pos, square, False)


def pawns_eg(pos, square=None):
    """Pawn evaluation in endgame."""
    if square is None:
        return sum_squares(pos, pawns_eg)

    v = 0

    if doubled_isolated(pos, square):
        v -= 56
    elif isolated(pos, square):
        v -= 15
    elif backward(pos, square):
        v -= 24

    v -= doubled(pos, square) * 56

    if connected(pos, square):
        cb = connected_bonus(pos, square)
        r = rank(pos, square)
        v += int(cb * (r - 3) / 4)

    v -= 27 * weak_unopposed_pawn(pos, square)
    v -= 56 * weak_lever(pos, square)

    blocked_value = blocked(pos, square)
    blocked_penalty = [0, -4, 4]
    if 0 <= blocked_value < len(blocked_penalty):
        v += blocked_penalty[blocked_value]

    return v


def weak_lever(pos, square=None):
    """Check if pawn has weak lever."""
    if square is None:
        return sum_squares(pos, weak_lever)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    if board_piece(pos, file, rank) != 'P':
        return 0

    # Check if there's an enemy pawn attacking diagonally
    if rank - 1 >= 0:
        if (file - 1 >= 0 and board_piece(pos, file - 1, rank - 1) == 'p') or \
           (file + 1 < 8 and board_piece(pos, file + 1, rank - 1) == 'p'):
            # Check if this pawn is weak (isolated or backward)
            if isolated(pos, square) or backward(pos, square):
                return 1

    return 0


# ============================================================================
# ATTACK HELPER FUNCTIONS
# ============================================================================

def pawn_attack(pos, square=None):
    """Count number of attacks on square by pawn."""
    if square is None:
        return sum_squares(pos, pawn_attack)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    v = 0
    # Check if there are pawns attacking from below (white pawns move up)
    if board_piece(pos, file - 1, rank + 1) == 'P':
        v += 1
    if board_piece(pos, file + 1, rank + 1) == 'P':
        v += 1
    return v


def king_attack(pos, square=None):
    """Count number of attacks on square by king."""
    if square is None:
        return sum_squares(pos, king_attack)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    # Check all 8 adjacent squares
    for i in range(8):
        ix = (i + (i > 3)) % 3 - 1
        iy = ((i + (i > 3)) // 3) - 1
        if board_piece(pos, file + ix, rank + iy) == 'K':
            return 1
    return 0


def knight_attack(pos, square=None, s2=None):
    """Count number of attacks on square by knight."""
    if square is None:
        return sum_squares(pos, knight_attack)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    v = 0
    # All 8 knight move directions
    for i in range(8):
        ix = ((i > 3) + 1) * (((i % 4) > 1) * 2 - 1)
        iy = (2 - (i > 3)) * ((i % 2 == 0) * 2 - 1)
        piece = board_piece(pos, file + ix, rank + iy)
        if piece == 'N':
            # If s2 is specified, check if this is the knight at s2
            if s2 is not None:
                if chess.square_file(s2) == file + ix and chess.square_rank(s2) == rank + iy:
                    v += 1
            else:
                v += 1
    return v


def bishop_xray_attack(pos, square=None, s2=None):
    """Count number of attacks on square by bishop (with x-ray through queens)."""
    if square is None:
        return sum_squares(pos, bishop_xray_attack)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    v = 0
    # All 4 diagonal directions
    for i in range(4):
        ix = ((i > 1) * 2 - 1)
        iy = ((i % 2 == 0) * 2 - 1)
        for d in range(1, 8):
            piece = board_piece(pos, file + d * ix, rank + d * iy)
            if piece == 'B':
                if s2 is not None:
                    if chess.square_file(s2) == file + d * ix and chess.square_rank(s2) == rank + d * iy:
                        v += 1
                else:
                    v += 1
            if piece != '-' and piece != 'Q' and piece != 'q':
                break
    return v


def rook_xray_attack(pos, square=None, s2=None):
    """Count number of attacks on square by rook (with x-ray through queens and rooks)."""
    if square is None:
        return sum_squares(pos, rook_xray_attack)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    v = 0
    # All 4 straight directions
    for i in range(4):
        ix = (i == 0) * -1 + (i == 1) * 1
        iy = (i == 2) * -1 + (i == 3) * 1
        for d in range(1, 8):
            piece = board_piece(pos, file + d * ix, rank + d * iy)
            if piece == 'R':
                if s2 is not None:
                    if chess.square_file(s2) == file + d * ix and chess.square_rank(s2) == rank + d * iy:
                        v += 1
                else:
                    v += 1
            if piece != '-' and piece != 'R' and piece != 'Q' and piece != 'q':
                break
    return v


def queen_attack(pos, square=None, s2=None):
    """Count number of attacks on square by queen."""
    if square is None:
        return sum_squares(pos, queen_attack)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    v = 0
    # All 8 directions (4 diagonal + 4 straight)
    for i in range(8):
        ix = (i + (i > 3)) % 3 - 1
        iy = ((i + (i > 3)) // 3) - 1
        for d in range(1, 8):
            piece = board_piece(pos, file + d * ix, rank + d * iy)
            if piece == 'Q':
                if s2 is not None:
                    if chess.square_file(s2) == file + d * ix and chess.square_rank(s2) == rank + d * iy:
                        v += 1
                else:
                    v += 1
            if piece != '-':
                break
    return v


def attack(pos, square=None):
    """Count total number of attacks on square by all pieces."""
    if square is None:
        return sum_squares(pos, attack)

    v = 0
    v += pawn_attack(pos, square)
    v += king_attack(pos, square)
    v += knight_attack(pos, square)
    v += bishop_xray_attack(pos, square)
    v += rook_xray_attack(pos, square)
    v += queen_attack(pos, square)
    return v


# ============================================================================
# MOBILITY HELPER FUNCTIONS
# ============================================================================

def mobility_area(pos, square=None):
    """
    Calculate mobility area.
    Excludes squares protected by enemy pawns, occupied by blocked pawns or king.
    """
    if square is None:
        return sum_squares(pos, mobility_area)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)
    piece = board_piece(pos, file_val, rank_val)

    # Exclude king and queen squares
    if piece == 'K' or piece == 'Q':
        return 0

    # Exclude squares attacked by enemy pawns
    if board_piece(pos, file_val - 1, rank_val - 1) == 'p':
        return 0
    if board_piece(pos, file_val + 1, rank_val - 1) == 'p':
        return 0

    # Exclude blocked pawns or pawns on ranks 2 and 3
    if piece == 'P':
        r = rank(pos, square)
        if r < 4 or board_piece(pos, file_val, rank_val - 1) != '-':
            return 0

    return 1


def mobility(pos, square=None):
    """Count number of attacked squares in the mobility area."""
    if square is None:
        return sum_squares(pos, mobility)

    file = chess.square_file(square)
    rank = chess.square_rank(square)
    piece = board_piece(pos, file, rank)

    if piece not in 'NBRQ':
        return 0

    v = 0
    # Check all squares for attacks
    for x in range(8):
        for y in range(8):
            target_square = chess.square(x, y)
            if not mobility_area(pos, target_square):
                continue

            target_piece = board_piece(pos, x, y)

            if piece == 'N' and knight_attack(pos, target_square, square) and target_piece != 'Q':
                v += 1
            elif piece == 'B' and bishop_xray_attack(pos, target_square, square) and target_piece != 'Q':
                v += 1
            elif piece == 'R' and rook_xray_attack(pos, target_square, square):
                v += 1
            elif piece == 'Q' and queen_attack(pos, target_square, square):
                v += 1

    return v


def mobility_bonus(pos, square=None, mg=True):
    """Mobility bonus for middlegame or endgame."""
    if square is None:
        return sum_squares(pos, mobility_bonus, mg)

    # Mobility bonus tables
    bonus_mg = [
        [-62, -53, -12, -4, 3, 13, 22, 28, 33],  # Knight
        [-48, -20, 16, 26, 38, 51, 55, 63, 63, 68, 81, 81, 91, 98],  # Bishop
        [-60, -20, 2, 3, 3, 11, 22, 31, 40, 40, 41, 48, 57, 57, 62],  # Rook
        [-30, -12, -8, -9, 20, 23, 23, 35, 38, 53, 64, 65, 65, 66, 67, 67, 72, 72, 77, 79, 93, 108, 108, 108, 110, 114, 114, 116]  # Queen
    ]

    bonus_eg = [
        [-81, -56, -31, -16, 5, 11, 17, 20, 25],  # Knight
        [-59, -23, -3, 13, 24, 42, 54, 57, 65, 73, 78, 86, 88, 97],  # Bishop
        [-78, -17, 23, 39, 70, 99, 103, 121, 134, 139, 158, 164, 168, 169, 172],  # Rook
        [-48, -30, -7, 19, 40, 55, 59, 75, 78, 96, 96, 100, 121, 127, 131, 133, 136, 141, 147, 150, 151, 168, 168, 171, 182, 182, 192, 219]  # Queen
    ]

    file = chess.square_file(square)
    rank = chess.square_rank(square)
    piece = board_piece(pos, file, rank)

    piece_index = 'NBRQ'.find(piece)
    if piece_index < 0:
        return 0

    mob = mobility(pos, square)
    bonus_table = bonus_mg if mg else bonus_eg

    # Make sure we don't go out of bounds
    if mob < len(bonus_table[piece_index]):
        return bonus_table[piece_index][mob]
    else:
        return bonus_table[piece_index][-1]


# ============================================================================
# PASSED PAWN HELPER FUNCTIONS
# ============================================================================

def candidate_passed(pos, square=None):
    """Check if pawn is passed or candidate passer."""
    if square is None:
        return sum_squares(pos, candidate_passed)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    if board_piece(pos, file, rank) != 'P':
        return 0

    # Check if there's a pawn of our color ahead
    for y in range(rank - 1, -1, -1):
        if board_piece(pos, file, y) == 'P':
            return 0

    # Check for enemy pawns ahead
    ty1 = 8  # enemy pawn same file
    ty2 = 8  # enemy pawn adjacent files
    for y in range(rank - 1, -1, -1):
        if board_piece(pos, file, y) == 'p':
            ty1 = y
        if board_piece(pos, file - 1, y) == 'p' or board_piece(pos, file + 1, y) == 'p':
            ty2 = y

    # Simple passed pawn
    if ty1 == 8 and ty2 >= rank - 1:
        return 1

    # Not a candidate if enemy pawns too close
    if ty2 < rank - 2 or ty1 < rank - 1:
        return 0

    # Check for candidate passer conditions
    if ty2 >= rank and ty1 == rank - 1 and rank < 4:
        # Can be pushed with friendly pawn support
        if (board_piece(pos, file - 1, rank + 1) == 'P' and
            board_piece(pos, file - 1, rank) != 'p' and
            board_piece(pos, file - 2, rank - 1) != 'p'):
            return 1
        if (board_piece(pos, file + 1, rank + 1) == 'P' and
            board_piece(pos, file + 1, rank) != 'p' and
            board_piece(pos, file + 2, rank - 1) != 'p'):
            return 1

    if board_piece(pos, file, rank - 1) == 'p':
        return 0

    # Check lever and support conditions
    lever = (board_piece(pos, file - 1, rank - 1) == 'p') + (board_piece(pos, file + 1, rank - 1) == 'p')
    leverpush = (board_piece(pos, file - 1, rank - 2) == 'p') + (board_piece(pos, file + 1, rank - 2) == 'p')
    phalanx = (board_piece(pos, file - 1, rank) == 'P') + (board_piece(pos, file + 1, rank) == 'P')

    if lever - supported(pos, square) > 1:
        return 0
    if leverpush - phalanx > 0:
        return 0
    if lever > 0 and leverpush > 0:
        return 0

    return 1


def passed_leverable(pos, square=None):
    """Candidate passers without infeasible levers."""
    if square is None:
        return sum_squares(pos, passed_leverable)

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    if not candidate_passed(pos, square):
        return 0

    if board_piece(pos, file, rank - 1) != 'p':
        return 1

    pos2 = colorflip(pos)
    for i in [-1, 1]:
        s1 = chess.square(file + i, rank)
        s2 = chess.square(file + i, 7 - rank)

        if (board_piece(pos, file + i, rank + 1) == 'P' and
            board_piece(pos, file + i, rank) not in 'pnbrqk' and
            (attack(pos, s1) > 0 or attack(pos2, s2) <= 1)):
            return 1

    return 0


def passed_rank(pos, square=None):
    """Bonus according to the rank of a passed pawn."""
    if square is None:
        return sum_squares(pos, passed_rank)

    if not passed_leverable(pos, square):
        return 0

    return rank(pos, square) - 1


def passed_file(pos, square=None):
    """Bonus according to the file of a passed pawn."""
    if square is None:
        return sum_squares(pos, passed_file)

    if not passed_leverable(pos, square):
        return 0

    f = file(pos, square)
    return min(f - 1, 8 - f)


def passed_block(pos, square=None):
    """Bonus if passed pawn is free to advance."""
    if square is None:
        return sum_squares(pos, passed_block)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    if not passed_leverable(pos, square):
        return 0

    r = rank(pos, square)
    if r < 4:
        return 0

    if board_piece(pos, file_val, rank_val - 1) != '-':
        return 0

    w = (5 * (r - 1) - 13) if r > 2 else 0
    if w <= 0:
        return 0

    pos2 = colorflip(pos)
    defended = 0
    unsafe = 0
    wunsafe = 0
    defended1 = 0
    unsafe1 = 0

    for y in range(rank_val - 1, -1, -1):
        sq = chess.square(file_val, y)
        if attack(pos, sq):
            defended += 1
        sq2 = chess.square(file_val, 7 - y)
        if attack(pos2, sq2):
            unsafe += 1
        sq_left = chess.square(file_val - 1, 7 - y)
        sq_right = chess.square(file_val + 1, 7 - y)
        if attack(pos2, sq_left) or attack(pos2, sq_right):
            wunsafe += 1

        if y == rank_val - 1:
            defended1 = defended
            unsafe1 = unsafe

    # Check for rooks/queens behind the pawn
    for y in range(rank_val + 1, 8):
        piece = board_piece(pos, file_val, y)
        if piece == 'R' or piece == 'Q':
            defended1 = defended = rank_val
        if piece == 'r' or piece == 'q':
            unsafe1 = unsafe = rank_val

    if unsafe == 0 and wunsafe == 0:
        k = 35
    elif unsafe == 0:
        k = 20
    elif unsafe1 == 0:
        k = 9
    else:
        k = 0

    if defended1 != 0:
        k += 5

    return k * w


def king_proximity(pos, square=None):
    """Endgame bonus based on king proximity to passed pawn."""
    if square is None:
        return sum_squares(pos, king_proximity)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    if not passed_leverable(pos, square):
        return 0

    r = rank(pos, square) - 1
    w = (5 * r - 13) if r > 2 else 0
    if w <= 0:
        return 0

    v = 0
    board = get_board(pos)

    # Find kings
    for x in range(8):
        for y in range(8):
            piece = board_piece(pos, x, y)
            if piece == 'k':  # Enemy king
                dist = max(abs(y - rank_val + 1), abs(x - file_val))
                v += int(min(max(dist, 0), 5) * 19 / 4) * w
            elif piece == 'K':  # Our king
                dist = max(abs(y - rank_val + 1), abs(x - file_val))
                v -= min(max(dist, 0), 5) * 2 * w
                if rank_val > 1:
                    dist2 = max(abs(y - rank_val + 2), abs(x - file_val))
                    v -= min(max(dist2, 0), 5) * w

    return v


# ============================================================================
# SPACE HELPER FUNCTIONS
# ============================================================================

def space_area(pos, square=None):
    """
    Number of safe squares available for minor pieces on the central four files
    on ranks 2 to 4. Safe squares one, two or three squares behind a friendly
    pawn are counted twice.
    """
    if square is None:
        return sum_squares(pos, space_area)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    r = rank(pos, square)
    f = file(pos, square)

    # Central four files (c-f or 3-6), ranks 2-4
    if not (2 <= r <= 4 and 3 <= f <= 6):
        return 0

    # Not occupied by our pawn
    if board_piece(pos, file_val, rank_val) == 'P':
        return 0

    # Not attacked by enemy pawns
    if board_piece(pos, file_val - 1, rank_val - 1) == 'p':
        return 0
    if board_piece(pos, file_val + 1, rank_val - 1) == 'p':
        return 0

    v = 1

    # Count twice if protected by pawn 1-3 squares behind
    pawn_behind = (board_piece(pos, file_val, rank_val - 1) == 'P' or
                   board_piece(pos, file_val, rank_val - 2) == 'P' or
                   board_piece(pos, file_val, rank_val - 3) == 'P')

    pos2 = colorflip(pos)
    sq2 = chess.square(file_val, 7 - rank_val)

    if pawn_behind and not attack(pos2, sq2):
        v += 1

    return v


def pieces_mg(pos, square=None):
    """
    Piece evaluation in middlegame.

    Evaluates piece-specific bonuses: outposts, rooks on files, trapped pieces, etc.
    """
    if square is None:
        return sum_squares(pos, pieces_mg)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)
    piece = board_piece(pos, file_val, rank_val)

    v = 0

    # Knight bonuses/penalties
    if piece == 'N':
        v += 56 * outpost(pos, square)
        v += 28 * reachable_outpost(pos, square)
        v += 5 * minor_behind_pawn(pos, square)
        v += 16 * knight_on_queen(pos, square)

    # Bishop bonuses/penalties
    elif piece == 'B':
        v += 30 * outpost(pos, square)
        v += 15 * reachable_outpost(pos, square)
        v += 6 * minor_behind_pawn(pos, square)
        v -= 4 * bishop_pawns(pos, square)
        v += 45 * long_diagonal_bishop(pos, square)

    # Rook bonuses/penalties
    elif piece == 'R':
        v += 7 * rook_on_file(pos, square)
        v -= 45 * trapped_rook(pos, square)
        v += 7 * rook_on_queen_file(pos, square)

    # Queen bonuses/penalties
    elif piece == 'Q':
        v -= 56 * weak_queen(pos, square)
        v += 0 * queen_infiltration(pos, square)  # More important in EG

    return v


def pieces_eg(pos, square=None):
    """
    Piece evaluation in endgame.

    Similar to middlegame but with different weights and emphasis.
    """
    if square is None:
        return sum_squares(pos, pieces_eg)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)
    piece = board_piece(pos, file_val, rank_val)

    v = 0

    # Knight bonuses/penalties
    if piece == 'N':
        v += 39 * outpost(pos, square)
        v += 20 * reachable_outpost(pos, square)
        v += 11 * minor_behind_pawn(pos, square)
        v += 12 * knight_on_queen(pos, square)

    # Bishop bonuses/penalties
    elif piece == 'B':
        v += 20 * outpost(pos, square)
        v += 10 * reachable_outpost(pos, square)
        v += 3 * minor_behind_pawn(pos, square)
        v -= 3 * bishop_pawns(pos, square)
        v += 20 * long_diagonal_bishop(pos, square)

    # Rook bonuses/penalties
    elif piece == 'R':
        v += 45 * rook_on_file(pos, square)
        v -= 28 * trapped_rook(pos, square)
        v += 11 * rook_on_queen_file(pos, square)

    # Queen bonuses/penalties
    elif piece == 'Q':
        v -= 28 * weak_queen(pos, square)
        v += 18 * queen_infiltration(pos, square)  # More important in EG

    return v


def mobility_mg(pos, square=None):
    """Mobility evaluation in middlegame."""
    if square is None:
        return sum_squares(pos, mobility_mg)
    return mobility_bonus(pos, square, True)


def mobility_eg(pos, square=None):
    """Mobility evaluation in endgame."""
    if square is None:
        return sum_squares(pos, mobility_eg)
    return mobility_bonus(pos, square, False)


def threats_mg(pos, square=None):
    """Threats evaluation in middlegame."""
    if square is None:
        # This function doesn't iterate over squares
        pass

    v = 0
    v += 69 * hanging(pos)
    v += 24 if king_threat(pos) > 0 else 0
    v += 48 * pawn_push_threat(pos)
    v += 173 * threat_safe_pawn(pos)
    v += 60 * slider_on_queen(pos)
    v += 16 * knight_on_queen(pos)
    v += 7 * restricted(pos)
    v += 14 * weak_queen_protection(pos)

    # Iterate over all squares for minor and rook threats
    for x in range(8):
        for y in range(8):
            s = chess.square(x, y)
            mt = minor_threat(pos, s)
            rt = rook_threat(pos, s)

            minor_bonus = [0, 5, 57, 77, 88, 79, 0]
            rook_bonus = [0, 3, 37, 42, 0, 58, 0]

            if 0 <= mt < len(minor_bonus):
                v += minor_bonus[mt]
            if 0 <= rt < len(rook_bonus):
                v += rook_bonus[rt]

    return v


def threats_eg(pos, square=None):
    """Threats evaluation in endgame."""
    if square is None:
        # This function doesn't iterate over squares
        pass

    v = 0
    v += 36 * hanging(pos)
    v += 89 if king_threat(pos) > 0 else 0
    v += 39 * pawn_push_threat(pos)
    v += 94 * threat_safe_pawn(pos)
    v += 18 * slider_on_queen(pos)
    v += 11 * knight_on_queen(pos)
    v += 7 * restricted(pos)

    # Iterate over all squares for minor and rook threats
    for x in range(8):
        for y in range(8):
            s = chess.square(x, y)
            mt = minor_threat(pos, s)
            rt = rook_threat(pos, s)

            minor_bonus = [0, 32, 41, 56, 119, 161, 0]
            rook_bonus = [0, 46, 68, 60, 38, 41, 0]

            if 0 <= mt < len(minor_bonus):
                v += minor_bonus[mt]
            if 0 <= rt < len(rook_bonus):
                v += rook_bonus[rt]

    return v


def passed_mg(pos, square=None):
    """Passed pawn evaluation in middlegame."""
    if square is None:
        return sum_squares(pos, passed_mg)

    if not passed_leverable(pos, square):
        return 0

    v = 0
    pr = passed_rank(pos, square)
    rank_bonus = [0, 10, 17, 15, 62, 168, 276]
    if 0 <= pr < len(rank_bonus):
        v += rank_bonus[pr]

    v += passed_block(pos, square)
    v -= 11 * passed_file(pos, square)

    return v


def passed_eg(pos, square=None):
    """Passed pawn evaluation in endgame."""
    if square is None:
        return sum_squares(pos, passed_eg)

    if not passed_leverable(pos, square):
        return 0

    v = 0
    v += king_proximity(pos, square)

    pr = passed_rank(pos, square)
    rank_bonus = [0, 28, 33, 41, 72, 177, 260]
    if 0 <= pr < len(rank_bonus):
        v += rank_bonus[pr]

    v += passed_block(pos, square)
    v -= 8 * passed_file(pos, square)

    return v


def space(pos, square=None):
    """Space evaluation."""
    if square is None:
        # Space is not calculated per square
        pass

    # Only calculate space if there's enough material
    if non_pawn_material(pos) + non_pawn_material(colorflip(pos)) < 12222:
        return 0

    piece_count = 0
    blocked_count = 0

    for x in range(8):
        for y in range(8):
            piece = board_piece(pos, x, y)

            # Count our pieces
            if piece in 'PNBRQK':
                piece_count += 1

            # Count blocked pawns
            if piece == 'P':
                # Blocked by enemy pawn ahead
                if board_piece(pos, x, y - 1) == 'p':
                    blocked_count += 1
                # Or blocked by enemy pawns 2 squares ahead on adjacent files
                elif (board_piece(pos, x - 1, y - 2) == 'p' and
                      board_piece(pos, x + 1, y - 2) == 'p'):
                    blocked_count += 1

            # Count blocked enemy pawns (reversed)
            if piece == 'p':
                if board_piece(pos, x, y + 1) == 'P':
                    blocked_count += 1
                elif (board_piece(pos, x - 1, y + 2) == 'P' and
                      board_piece(pos, x + 1, y + 2) == 'P'):
                    blocked_count += 1

    weight = piece_count - 3 + min(blocked_count, 9)
    area = space_area(pos)

    return int(area * weight * weight / 16)


# ============================================================================
# WINNABLE HELPER FUNCTIONS
# ============================================================================

def winnable(pos):
    """
    Computes the winnable correction value for the position.
    Second order bonus/malus based on attacking/defending status of the players.
    """
    pawns = 0
    kx = [0, 0]
    ky = [0, 0]
    flanks = [0, 0]

    for x in range(8):
        open_file = [0, 0]
        for y in range(8):
            piece = board_piece(pos, x, y)
            if piece.upper() == 'P':
                open_file[0 if piece == 'P' else 1] = 1
                pawns += 1
            if piece.upper() == 'K':
                kx[0 if piece == 'K' else 1] = x
                ky[0 if piece == 'K' else 1] = y

        if open_file[0] + open_file[1] > 0:
            flanks[0 if x < 4 else 1] = 1

    pos2 = colorflip(pos)
    passed_count = candidate_passed(pos) + candidate_passed(pos2)

    both_flanks = 1 if (flanks[0] and flanks[1]) else 0
    outflanking = abs(kx[0] - kx[1]) - abs(ky[0] - ky[1])
    pure_pawn = 1 if (non_pawn_material(pos) + non_pawn_material(pos2)) == 0 else 0
    almost_unwinnable = 1 if (outflanking < 0 and both_flanks == 0) else 0
    infiltration = 1 if (ky[0] < 4 or ky[1] > 3) else 0

    return (9 * passed_count +
            12 * pawns +
            9 * outflanking +
            21 * both_flanks +
            24 * infiltration +
            51 * pure_pawn -
            43 * almost_unwinnable -
            110)


def king_mg(pos, square=None):
    """
    King evaluation in middlegame.

    Evaluates king safety including shelter, pawn storm, and king danger.
    """
    if square is None:
        # King evaluation is positional, not per-square
        # Return the evaluation once
        v = 0
        kd = king_danger(pos)
        v -= shelter_strength(pos)
        v += shelter_storm(pos)
        v += int(kd * kd / 4096)
        v += 8 * flank_attack(pos)
        v += 17 * pawnless_flank(pos)
        return v
    return 0


def king_eg(pos, square=None):
    """
    King evaluation in endgame.

    In endgame, king activity becomes important.
    """
    if square is None:
        # King evaluation is positional, not per-square
        v = 0
        v -= 16 * king_pawn_distance(pos)
        v += endgame_shelter(pos)
        v += 95 * pawnless_flank(pos)
        v += int(king_danger(pos) / 16)
        return v
    return 0


def winnable_total_mg(pos, v=None):
    """Winnable adjustment in middlegame."""
    if v is None:
        v = middle_game_evaluation(pos, True)

    sign = 1 if v > 0 else (-1 if v < 0 else 0)
    w = winnable(pos)

    return sign * max(min(w + 50, 0), -abs(v))


def winnable_total_eg(pos, v=None):
    """Winnable adjustment in endgame."""
    if v is None:
        v = end_game_evaluation(pos, True)

    sign = 1 if v > 0 else (-1 if v < 0 else 0)
    w = winnable(pos)

    return sign * max(w, -abs(v))


# ============================================================================
# THREAT HELPER FUNCTIONS
# ============================================================================

def weak_enemies(pos, square=None):
    """Enemies not defended by a pawn and under our attack."""
    if square is None:
        return sum_squares(pos, weak_enemies)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)
    piece = board_piece(pos, file_val, rank_val)

    if piece not in 'pnbrqk':
        return 0

    # Defended by enemy pawn
    if board_piece(pos, file_val - 1, rank_val - 1) == 'p':
        return 0
    if board_piece(pos, file_val + 1, rank_val - 1) == 'p':
        return 0

    # Must be under our attack
    if not attack(pos, square):
        return 0

    # Check if it's poorly defended
    pos2 = colorflip(pos)
    sq2 = chess.square(file_val, 7 - rank_val)
    if attack(pos, square) <= 1 and attack(pos2, sq2) > 1:
        return 0

    return 1


def hanging(pos, square=None):
    """Weak enemies not defended by opponent or non-pawn weak enemies attacked twice."""
    if square is None:
        return sum_squares(pos, hanging)

    if not weak_enemies(pos, square):
        return 0

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)
    piece = board_piece(pos, file_val, rank_val)

    # Non-pawn pieces attacked twice
    if piece != 'p' and attack(pos, square) > 1:
        return 1

    # Not defended by opponent
    pos2 = colorflip(pos)
    sq2 = chess.square(file_val, 7 - rank_val)
    if not attack(pos2, sq2):
        return 1

    return 0


def king_threat(pos, square=None):
    """Threat by king."""
    if square is None:
        return sum_squares(pos, king_threat)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)
    piece = board_piece(pos, file_val, rank_val)

    if piece not in 'pnbrq':
        return 0

    if not weak_enemies(pos, square):
        return 0

    if not king_attack(pos, square):
        return 0

    return 1


def pawn_push_threat(pos, square=None):
    """Bonus if some pawns can safely push and attack an enemy piece."""
    if square is None:
        return sum_squares(pos, pawn_push_threat)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)
    piece = board_piece(pos, file_val, rank_val)

    if piece not in 'pnbrqk':
        return 0

    for ix in [-1, 1]:
        # Single push
        if (board_piece(pos, file_val + ix, rank_val + 2) == 'P' and
            board_piece(pos, file_val + ix, rank_val + 1) == '-' and
            board_piece(pos, file_val + ix - 1, rank_val) != 'p' and
            board_piece(pos, file_val + ix + 1, rank_val) != 'p'):

            sq = chess.square(file_val + ix, rank_val + 1)
            pos2 = colorflip(pos)
            sq2 = chess.square(file_val + ix, 6 - rank_val)

            if attack(pos, sq) or not attack(pos2, sq2):
                return 1

        # Double push from rank 4 (y=3)
        if (rank_val == 3 and
            board_piece(pos, file_val + ix, rank_val + 3) == 'P' and
            board_piece(pos, file_val + ix, rank_val + 2) == '-' and
            board_piece(pos, file_val + ix, rank_val + 1) == '-' and
            board_piece(pos, file_val + ix - 1, rank_val) != 'p' and
            board_piece(pos, file_val + ix + 1, rank_val) != 'p'):

            sq = chess.square(file_val + ix, rank_val + 1)
            pos2 = colorflip(pos)
            sq2 = chess.square(file_val + ix, 6 - rank_val)

            if attack(pos, sq) or not attack(pos2, sq2):
                return 1

    return 0


def threat_safe_pawn(pos, square=None):
    """Non-pawn enemies attacked by a safe pawn."""
    if square is None:
        return sum_squares(pos, threat_safe_pawn)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)
    piece = board_piece(pos, file_val, rank_val)

    if piece not in 'nbrq':
        return 0

    if not pawn_attack(pos, square):
        return 0

    # Check if the attacking pawns are safe
    if board_piece(pos, file_val - 1, rank_val + 1) == 'P':
        sq_left = chess.square(file_val - 1, rank_val + 1)
        if attack(pos, sq_left) or not attack(colorflip(pos), chess.square(file_val - 1, 6 - rank_val)):
            return 1

    if board_piece(pos, file_val + 1, rank_val + 1) == 'P':
        sq_right = chess.square(file_val + 1, rank_val + 1)
        if attack(pos, sq_right) or not attack(colorflip(pos), chess.square(file_val + 1, 6 - rank_val)):
            return 1

    return 0


def queen_count(pos, square=None):
    """Count number of our queens."""
    if square is None:
        return sum_squares(pos, queen_count)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    if board_piece(pos, file_val, rank_val) == 'Q':
        return 1
    return 0


def queen_attack_diagonal(pos, square=None, s2=None):
    """Count number of attacks on square by queen only with diagonal direction."""
    if square is None:
        return sum_squares(pos, queen_attack_diagonal)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    v = 0
    # Check all 4 diagonal directions
    for i in range(8):
        ix = (i + (i > 3)) % 3 - 1
        iy = ((i + (i > 3)) // 3) - 1

        # Skip non-diagonal directions
        if ix == 0 or iy == 0:
            continue

        for d in range(1, 8):
            piece = board_piece(pos, file_val + d * ix, rank_val + d * iy)
            if piece == 'Q':
                if s2 is not None:
                    if chess.square_file(s2) == file_val + d * ix and chess.square_rank(s2) == rank_val + d * iy:
                        v += 1
                else:
                    v += 1
            if piece != '-':
                break

    return v


def slider_on_queen(pos, square=None):
    """Bonus for safe slider attack threats on opponent queen."""
    if square is None:
        return sum_squares(pos, slider_on_queen)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    pos2 = colorflip(pos)

    if queen_count(pos2) != 1:
        return 0

    if board_piece(pos, file_val, rank_val) == 'P':
        return 0

    if board_piece(pos, file_val - 1, rank_val - 1) == 'p':
        return 0
    if board_piece(pos, file_val + 1, rank_val - 1) == 'p':
        return 0

    if attack(pos, square) <= 1:
        return 0

    if not mobility_area(pos, square):
        return 0

    sq2 = chess.square(file_val, 7 - rank_val)
    diagonal = queen_attack_diagonal(pos2, sq2)

    v = 2 if queen_count(pos) == 0 else 1

    if diagonal and bishop_xray_attack(pos, square):
        return v

    if not diagonal and rook_xray_attack(pos, square) and queen_attack(pos2, sq2):
        return v

    return 0


def knight_on_queen(pos, square=None):
    """Bonus for safe knight attack threats on opponent queen."""
    if square is None:
        return sum_squares(pos, knight_on_queen)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    pos2 = colorflip(pos)

    # Find enemy queen
    qx = -1
    qy = -1
    for x in range(8):
        for y in range(8):
            if board_piece(pos, x, y) == 'q':
                if qx >= 0 or qy >= 0:
                    return 0  # Multiple queens
                qx = x
                qy = y

    if queen_count(pos2) != 1:
        return 0

    if board_piece(pos, file_val, rank_val) == 'P':
        return 0

    if board_piece(pos, file_val - 1, rank_val - 1) == 'p':
        return 0
    if board_piece(pos, file_val + 1, rank_val - 1) == 'p':
        return 0

    sq2 = chess.square(file_val, 7 - rank_val)
    if attack(pos, square) <= 1 and attack(pos2, sq2) > 1:
        return 0

    if not mobility_area(pos, square):
        return 0

    if not knight_attack(pos, square):
        return 0

    v = 2 if queen_count(pos) == 0 else 1

    # Check if square is a knight move away from queen
    if abs(qx - file_val) == 2 and abs(qy - rank_val) == 1:
        return v
    if abs(qx - file_val) == 1 and abs(qy - rank_val) == 2:
        return v

    return 0


def restricted(pos, square=None):
    """Bonus for restricting their piece moves."""
    if square is None:
        return sum_squares(pos, restricted)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    if attack(pos, square) == 0:
        return 0

    pos2 = colorflip(pos)
    sq2 = chess.square(file_val, 7 - rank_val)

    if not attack(pos2, sq2):
        return 0

    if pawn_attack(pos2, sq2) > 0:
        return 0

    if attack(pos2, sq2) > 1 and attack(pos, square) == 1:
        return 0

    return 1


def minor_threat(pos, square=None):
    """Threat type for knight and bishop attacking pieces."""
    if square is None:
        return sum_squares(pos, minor_threat)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)
    piece = board_piece(pos, file_val, rank_val)

    piece_type = 'pnbrqk'.find(piece)
    if piece_type < 0:
        return 0

    if not knight_attack(pos, square) and not bishop_xray_attack(pos, square):
        return 0

    # Complex condition for valid threats
    pos2 = colorflip(pos)
    sq2 = chess.square(file_val, 7 - rank_val)

    if not (piece == 'p' or
            not (board_piece(pos, file_val - 1, rank_val - 1) == 'p' or
                 board_piece(pos, file_val + 1, rank_val - 1) == 'p' or
                 (attack(pos, square) <= 1 and attack(pos2, sq2) > 1)) and
            weak_enemies(pos, square)):
        return 0

    return piece_type + 1


def rook_threat(pos, square=None):
    """Threat type for rook attacking pieces."""
    if square is None:
        return sum_squares(pos, rook_threat)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)
    piece = board_piece(pos, file_val, rank_val)

    piece_type = 'pnbrqk'.find(piece)
    if piece_type < 0:
        return 0

    if not weak_enemies(pos, square):
        return 0

    if not rook_xray_attack(pos, square):
        return 0

    return piece_type + 1


def weak_queen_protection(pos, square=None):
    """Bonus if weak piece is only protected by a queen."""
    if square is None:
        return sum_squares(pos, weak_queen_protection)

    if not weak_enemies(pos, square):
        return 0

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    pos2 = colorflip(pos)
    sq2 = chess.square(file_val, 7 - rank_val)

    if not queen_attack(pos2, sq2):
        return 0

    return 1


# ============================================================================
# KING SAFETY EVALUATION
# ============================================================================

def king_square(pos):
    """
    Find the king's square.
    
    Returns:
        Square index (0-63) of the side-to-move's king
    """
    board = get_board(pos)
    king_squares = board.pieces(chess.KING, board.turn)
    if king_squares:
        return king_squares.pop()
    return None


def king_ring(pos, square=None):
    """
    Check if square is in the king ring (3x3 area around king).
    
    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares
    
    Returns:
        1 if square is in king ring, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, king_ring)
    
    king_sq = king_square(pos)
    if king_sq is None:
        return 0
    
    king_file = chess.square_file(king_sq)
    king_rank = chess.square_rank(king_sq)
    
    sq_file = chess.square_file(square)
    sq_rank = chess.square_rank(square)
    
    # Check if square is within 1 square of king (3x3 area)
    if abs(sq_file - king_file) <= 1 and abs(sq_rank - king_rank) <= 1:
        return 1
    
    return 0


def weak_squares(pos, square=None):
    """
    Check if a square is weak (attacked by opponent, poorly defended).
    
    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares
    
    Returns:
        1 if square is weak, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, weak_squares)
    
    # If we attack it, check if opponent attacks it strongly
    if attack(pos, square):
        pos2 = colorflip(pos)
        sq2 = chess.square(chess.square_file(square), 7 - chess.square_rank(square))
        opp_attack = attack(pos2, sq2)
        
        # Heavily attacked by opponent
        if opp_attack >= 2:
            return 0
        
        # Not attacked by opponent at all
        if opp_attack == 0:
            return 1
        
        # Attacked by opponent king or queen
        if king_attack(pos2, sq2) or queen_attack(pos2, sq2):
            return 1
    
    return 0


def weak_bonus(pos, square=None):
    """
    Bonus for weak squares in king ring.
    
    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares
    
    Returns:
        1 if square is weak and in king ring, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, weak_bonus)
    
    if not weak_squares(pos, square):
        return 0
    
    if not king_ring(pos, square):
        return 0
    
    return 1


def knight_defender(pos, square=None):
    """
    Check if a square is defended by a knight and adjacent to king.
    
    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares
    
    Returns:
        1 if defended by knight and king attacks it, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, knight_defender)
    
    if knight_attack(pos, square) and king_attack(pos, square):
        return 1
    
    return 0


def blockers_for_king(pos, square=None):
    """
    Check if piece is pinned (blocking attack on king).
    
    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares
    
    Returns:
        1 if piece is pinned, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, blockers_for_king)
    
    # Check if this piece is pinned in the opponent's view
    pos2 = colorflip(pos)
    sq2 = chess.square(chess.square_file(square), 7 - chess.square_rank(square))

    board = get_board(pos2)
    if board.is_pinned(not board.turn, sq2):
        return 1
    
    return 0


def check(pos, square, piece_type):
    """
    Check if a piece at square gives check.
    
    Args:
        pos: FEN string
        square: Chess square (0-63)
        piece_type: 0=queen, 1=rook, 2=bishop, 3=knight
    
    Returns:
        1 if piece gives check, 0 otherwise
    """
    board = get_board(pos)
    
    # Map piece type to chess piece
    piece_map = {
        0: chess.QUEEN,
        1: chess.ROOK,
        2: chess.BISHOP,
        3: chess.KNIGHT
    }
    
    if piece_type not in piece_map:
        return 0
    
    piece = piece_map[piece_type]
    
    # Get opponent king square
    opp_king_squares = board.pieces(chess.KING, not board.turn)
    if not opp_king_squares:
        return 0
    
    opp_king_sq = opp_king_squares.pop()
    
    # Check if this piece type from this square attacks the opponent king
    attacks = board.attacks_mask(square)
    if attacks & chess.BB_SQUARES[opp_king_sq]:
        # Verify the piece at square is the right type
        piece_at_sq = board.piece_at(square)
        if piece_at_sq and piece_at_sq.piece_type == piece and piece_at_sq.color == board.turn:
            return 1
    
    return 0


def safe_check(pos, square, piece_type):
    """
    Check if a piece can give a safe check.
    
    Args:
        pos: FEN string
        square: Not used (checks all squares)
        piece_type: 0=queen, 1=rook, 2=bishop, 3=knight
    
    Returns:
        Number of safe checks possible
    """
    board = get_board(pos)
    
    # Get opponent king square
    opp_king_squares = board.pieces(chess.KING, not board.turn)
    if not opp_king_squares:
        return 0
    
    opp_king_sq = opp_king_squares.pop()
    
    # Map piece type
    piece_map = {
        0: chess.QUEEN,
        1: chess.ROOK,
        2: chess.BISHOP,
        3: chess.KNIGHT
    }
    
    if piece_type not in piece_map:
        return 0
    
    piece = piece_map[piece_type]
    
    # Count safe checking squares
    safe_checks = 0
    
    # Get all squares that this piece type could check from
    king_file = chess.square_file(opp_king_sq)
    king_rank = chess.square_rank(opp_king_sq)
    
    for sq in chess.SQUARES:
        # Create a temporary board with piece at this square
        test_board = board.copy()
        
        # Check if square is empty or occupied by our piece
        if test_board.piece_at(sq) and test_board.piece_at(sq).color != board.turn:
            continue
        
        # Temporarily place our piece there
        test_board.set_piece_at(sq, chess.Piece(piece, board.turn))
        
        # Check if it gives check
        if test_board.is_check():
            # Check if the square is safe (not attacked by opponent)
            pos2 = colorflip(pos)
            sq2 = chess.square(chess.square_file(sq), 7 - chess.square_rank(sq))
            
            if attack(pos2, sq2) == 0:
                safe_checks += 1
    
    return min(safe_checks, 10)  # Cap at reasonable number


def unsafe_checks(pos, square=None):
    """
    Count unsafe checks (checks that are not safe).
    
    Args:
        pos: FEN string
        square: Chess square (0-63), or None to sum all squares
    
    Returns:
        1 if square provides unsafe check, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, unsafe_checks)
    
    # Check each piece type
    for piece_type in [0, 1, 2]:  # Queen, Rook, Bishop
        if check(pos, square, piece_type) and safe_check(pos, None, piece_type) == 0:
            return 1
    
    return 0



def king_attackers_count(pos):
    """
    Count number of pieces attacking king ring.
    
    Returns:
        Number of attackers
    """
    count = 0
    board = get_board(pos)
    
    king_sq = king_square(pos)
    if king_sq is None:
        return 0
    
    king_file = chess.square_file(king_sq)
    king_rank = chess.square_rank(king_sq)
    
    # Check all squares in king ring
    for file_offset in [-1, 0, 1]:
        for rank_offset in [-1, 0, 1]:
            target_file = king_file + file_offset
            target_rank = king_rank + rank_offset
            
            if 0 <= target_file < 8 and 0 <= target_rank < 8:
                sq = chess.square(target_file, target_rank)
                
                # Check if opponent attacks this square
                pos2 = colorflip(pos)
                sq2 = chess.square(target_file, 7 - target_rank)
                
                if attack(pos2, sq2) > 0:
                    count += 1
    
    return count


def king_attackers_weight(pos):
    """
    Calculate weight of king attackers (by piece value).
    
    Returns:
        Weighted sum of attackers
    """
    weight = 0
    board = get_board(pos)
    
    king_sq = king_square(pos)
    if king_sq is None:
        return 0
    
    king_file = chess.square_file(king_sq)
    king_rank = chess.square_rank(king_sq)
    
    # Attacker weights
    piece_weights = {
        chess.PAWN: 0,
        chess.KNIGHT: 2,
        chess.BISHOP: 2,
        chess.ROOK: 3,
        chess.QUEEN: 5
    }
    
    # Check all opponent pieces
    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        if piece and piece.color != board.turn:
            # Check if this piece attacks king ring
            attacks = board.attacks_mask(sq)
            
            # Check each square in king ring
            for file_offset in [-1, 0, 1]:
                for rank_offset in [-1, 0, 1]:
                    target_file = king_file + file_offset
                    target_rank = king_rank + rank_offset
                    
                    if 0 <= target_file < 8 and 0 <= target_rank < 8:
                        target_sq = chess.square(target_file, target_rank)
                        
                        if attacks & chess.BB_SQUARES[target_sq]:
                            weight += piece_weights.get(piece.piece_type, 0)
                            break  # Count each attacker only once
                else:
                    continue
                break
    
    return weight


def king_attacks(pos):
    """
    Count attacks on squares adjacent to king.
    
    Returns:
        Number of attacked squares around king
    """
    attacks_count = 0
    board = get_board(pos)
    
    king_sq = king_square(pos)
    if king_sq is None:
        return 0
    
    king_file = chess.square_file(king_sq)
    king_rank = chess.square_rank(king_sq)
    
    # Check all squares adjacent to king
    for file_offset in [-1, 0, 1]:
        for rank_offset in [-1, 0, 1]:
            if file_offset == 0 and rank_offset == 0:
                continue
            
            target_file = king_file + file_offset
            target_rank = king_rank + rank_offset
            
            if 0 <= target_file < 8 and 0 <= target_rank < 8:
                sq = chess.square(target_file, target_rank)
                
                # Check if opponent attacks this square
                pos2 = colorflip(pos)
                sq2 = chess.square(target_file, 7 - target_rank)
                
                if attack(pos2, sq2) > 0:
                    attacks_count += 1
    
    return attacks_count



def shelter_strength(pos):
    """
    Evaluate pawn shelter strength in front of king.
    
    Returns:
        Shelter strength bonus (higher is better)
    """
    board = get_board(pos)
    king_sq = king_square(pos)
    
    if king_sq is None:
        return 0
    
    king_file = chess.square_file(king_sq)
    king_rank = chess.square_rank(king_sq)
    
    bonus = 0
    
    # Check 3 files around king (left, center, right)
    for file_offset in [-1, 0, 1]:
        target_file = king_file + file_offset
        
        if not (0 <= target_file < 8):
            continue
        
        # Look for friendly pawns in front of king
        found_pawn = False
        pawn_distance = 7
        
        for rank in range(king_rank + 1, 8):
            sq = chess.square(target_file, rank)
            piece = board.piece_at(sq)
            
            if piece and piece.piece_type == chess.PAWN and piece.color == board.turn:
                found_pawn = True
                pawn_distance = rank - king_rank
                break
        
        # Bonus based on pawn distance (closer is better)
        if found_pawn:
            if pawn_distance == 1:
                bonus += 15  # Pawn directly in front
            elif pawn_distance == 2:
                bonus += 10  # Pawn 2 squares away
            elif pawn_distance == 3:
                bonus += 5   # Pawn 3 squares away
        else:
            bonus -= 20  # Penalty for missing pawn
    
    return bonus


def shelter_storm(pos):
    """
    Evaluate opponent pawn storm against king.
    
    Returns:
        Storm penalty (higher is worse for us)
    """
    board = get_board(pos)
    king_sq = king_square(pos)
    
    if king_sq is None:
        return 0
    
    king_file = chess.square_file(king_sq)
    king_rank = chess.square_rank(king_sq)
    
    penalty = 0
    
    # Check 3 files around king for opponent pawns
    for file_offset in [-1, 0, 1]:
        target_file = king_file + file_offset
        
        if not (0 <= target_file < 8):
            continue
        
        # Look for opponent pawns advancing toward king
        for rank in range(king_rank + 1, 8):
            sq = chess.square(target_file, rank)
            piece = board.piece_at(sq)
            
            if piece and piece.piece_type == chess.PAWN and piece.color != board.turn:
                pawn_distance = rank - king_rank
                
                # Penalty based on how close the storm pawn is
                if pawn_distance <= 2:
                    penalty += 30
                elif pawn_distance == 3:
                    penalty += 15
                elif pawn_distance == 4:
                    penalty += 5
                break
    
    return penalty


def endgame_shelter(pos):
    """
    Endgame shelter evaluation (different from middlegame).
    
    Returns:
        Endgame shelter bonus
    """
    board = get_board(pos)
    king_sq = king_square(pos)
    
    if king_sq is None:
        return 0
    
    king_file = chess.square_file(king_sq)
    king_rank = chess.square_rank(king_sq)
    
    bonus = 0
    
    # In endgame, king activity is important
    # Bonus for centralized king
    center_distance = abs(king_file - 3.5) + abs(king_rank - 3.5)
    bonus += int((7 - center_distance) * 3)
    
    # Small bonus for nearby pawns
    for file_offset in [-1, 0, 1]:
        for rank_offset in [-1, 0, 1]:
            target_file = king_file + file_offset
            target_rank = king_rank + rank_offset
            
            if 0 <= target_file < 8 and 0 <= target_rank < 8:
                sq = chess.square(target_file, target_rank)
                piece = board.piece_at(sq)
                
                if piece and piece.piece_type == chess.PAWN and piece.color == board.turn:
                    bonus += 5
    
    return bonus



def flank_attack(pos):
    """
    Evaluate attacks on the king's flank.
    
    Returns:
        Number of attacks on king's flank
    """
    board = get_board(pos)
    king_sq = king_square(pos)
    
    if king_sq is None:
        return 0
    
    king_file = chess.square_file(king_sq)
    
    # Determine king's flank (queenside: files 0-3, kingside: files 4-7)
    if king_file < 4:
        flank_files = [0, 1, 2, 3]
    else:
        flank_files = [4, 5, 6, 7]
    
    attacks = 0
    
    # Count opponent pieces attacking flank
    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        if piece and piece.color != board.turn:
            piece_attacks = board.attacks_mask(sq)
            
            # Check if piece attacks any square in king's flank
            for file_num in flank_files:
                for rank in range(8):
                    target_sq = chess.square(file_num, rank)
                    if piece_attacks & chess.BB_SQUARES[target_sq]:
                        attacks += 1
                        break  # Count each piece once per file
    
    return min(attacks, 20)  # Cap at reasonable number


def flank_defense(pos):
    """
    Evaluate defense of the king's flank.
    
    Returns:
        Number of defenders on king's flank
    """
    board = get_board(pos)
    king_sq = king_square(pos)
    
    if king_sq is None:
        return 0
    
    king_file = chess.square_file(king_sq)
    
    # Determine king's flank
    if king_file < 4:
        flank_files = [0, 1, 2, 3]
    else:
        flank_files = [4, 5, 6, 7]
    
    defenders = 0
    
    # Count our pieces defending flank
    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        if piece and piece.color == board.turn and piece.piece_type != chess.KING:
            piece_attacks = board.attacks_mask(sq)
            
            # Check if piece defends any square in king's flank
            for file_num in flank_files:
                for rank in range(8):
                    target_sq = chess.square(file_num, rank)
                    if piece_attacks & chess.BB_SQUARES[target_sq]:
                        defenders += 1
                        break  # Count each piece once per file
    
    return min(defenders, 20)  # Cap at reasonable number


def pawnless_flank(pos):
    """
    Check if king's flank has no pawns (vulnerable).
    
    Returns:
        1 if flank is pawnless, 0 otherwise
    """
    board = get_board(pos)
    king_sq = king_square(pos)
    
    if king_sq is None:
        return 0
    
    king_file = chess.square_file(king_sq)
    
    # Determine king's flank
    if king_file < 4:
        flank_files = [0, 1, 2, 3]
    else:
        flank_files = [4, 5, 6, 7]
    
    # Check for any pawns in the flank
    for file_num in flank_files:
        for rank in range(8):
            sq = chess.square(file_num, rank)
            piece = board.piece_at(sq)
            
            if piece and piece.piece_type == chess.PAWN and piece.color == board.turn:
                return 0  # Found a pawn
    
    return 1  # No pawns found


def king_pawn_distance(pos):
    """
    Calculate average distance from king to friendly pawns (endgame metric).
    
    Returns:
        Average distance to pawns
    """
    board = get_board(pos)
    king_sq = king_square(pos)
    
    if king_sq is None:
        return 0
    
    king_file = chess.square_file(king_sq)
    king_rank = chess.square_rank(king_sq)
    
    total_distance = 0
    pawn_count = 0
    
    # Find all friendly pawns
    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        
        if piece and piece.piece_type == chess.PAWN and piece.color == board.turn:
            pawn_file = chess.square_file(sq)
            pawn_rank = chess.square_rank(sq)
            
            # Chebyshev distance (max of file/rank distance)
            distance = max(abs(king_file - pawn_file), abs(king_rank - pawn_rank))
            total_distance += distance
            pawn_count += 1
    
    if pawn_count == 0:
        return 0
    
    return total_distance // pawn_count



def queen_count(pos):
    """
    Count queens on the board.
    
    Returns:
        Number of queens for side to move
    """
    board = get_board(pos)
    return len(board.pieces(chess.QUEEN, board.turn))


def king_danger(pos):
    """
    Calculate king danger score (main king safety metric).
    
    Returns:
        King danger score (higher is more dangerous)
    """
    count = king_attackers_count(pos)
    weight = king_attackers_weight(pos)
    kingAttacks = king_attacks(pos)
    weak = weak_bonus(pos)
    unsafeChecks = unsafe_checks(pos)
    blockersForKing = blockers_for_king(pos)
    kingFlankAttack = flank_attack(pos)
    kingFlankDefense = flank_defense(pos)
    noQueen = 1 if queen_count(pos) == 0 else 0
    
    # Calculate danger score (formula from Stockfish)
    v = count * weight
    v += 69 * kingAttacks
    v += 185 * weak
    v -= 100 if knight_defender(colorflip(pos)) > 0 else 0
    v += 148 * unsafeChecks
    v += 98 * blockersForKing
    v -= 4 * kingFlankDefense
    v += int(3 * kingFlankAttack * kingFlankAttack / 8)
    v -= 873 * noQueen
    v -= int((6 * (shelter_strength(pos) - shelter_storm(pos)) / 8))
    v += mobility_mg(pos) - mobility_mg(colorflip(pos))
    v += 37
    v += int(772 * min(safe_check(pos, None, 3), 1.45))
    v += int(1084 * min(safe_check(pos, None, 2), 1.75))
    v += int(645 * min(safe_check(pos, None, 1), 1.50))
    v += int(792 * min(safe_check(pos, None, 0), 1.62))
    
    if v > 100:
        return v
    
    return 0



# ============================================================================
# PIECES EVALUATION
# ============================================================================

def outpost_square(pos, square=None):
    """
    Check if square is a good outpost square for knight or bishop.

    An outpost square is:
    - On ranks 4-6 (relative)
    - Defended by own pawn
    - Not attacked by enemy pawns

    Returns:
        1 if square is outpost square, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, outpost_square)

    r = rank(pos, square)

    # Must be on ranks 4-6
    if r < 4 or r > 6:
        return 0

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    # Must be defended by own pawn
    if (board_piece(pos, file_val - 1, rank_val + 1) != 'P' and
        board_piece(pos, file_val + 1, rank_val + 1) != 'P'):
        return 0

    # Must not be attacked by enemy pawn spans
    if pawn_attacks_span(pos, square):
        return 0

    return 1


def outpost(pos, square=None):
    """
    Knight or bishop on outpost square.

    Returns:
        1 if piece is on outpost, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, outpost)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)
    piece = board_piece(pos, file_val, rank_val)

    if piece != 'N' and piece != 'B':
        return 0

    if not outpost_square(pos, square):
        return 0

    return 1


def reachable_outpost(pos, square=None):
    """
    Knights and bishops which can reach an outpost square in one move.

    Returns:
        0/1/2 depending on support level
    """
    if square is None:
        return sum_squares(pos, reachable_outpost)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)
    piece = board_piece(pos, file_val, rank_val)

    if piece != 'N' and piece != 'B':
        return 0

    board = get_board(pos)
    max_value = 0

    # Check all potential outpost squares (ranks 4-6, files 0-7)
    for target_file in range(8):
        for target_rank in range(2, 5):  # Relative ranks 3-5 (0-indexed)
            target_sq = chess.square(target_file, target_rank)

            # Skip if square is occupied by our pieces
            if board.piece_at(target_sq) and board.piece_at(target_sq).color == board.turn:
                continue

            # Check if piece can reach this square
            can_reach = False
            if piece == 'N' and knight_attack(pos, target_sq, square):
                can_reach = True
            elif piece == 'B' and bishop_xray_attack(pos, target_sq, square):
                can_reach = True

            if can_reach and outpost_square(pos, target_sq):
                # Check pawn support
                support = 1
                if (board_piece(pos, target_file - 1, target_rank + 1) == 'P' or
                    board_piece(pos, target_file + 1, target_rank + 1) == 'P'):
                    support = 2

                max_value = max(max_value, support)

    return max_value


def minor_behind_pawn(pos, square=None):
    """
    Knight or bishop when behind a pawn.

    Returns:
        1 if minor piece is behind pawn, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, minor_behind_pawn)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)
    piece = board_piece(pos, file_val, rank_val)

    if piece != 'N' and piece != 'B':
        return 0

    # Check if there is a pawn in front
    if board_piece(pos, file_val, rank_val - 1).upper() != 'P':
        return 0

    return 1


def bishop_pawns(pos, square=None):
    """
    Number of pawns on the same color square as the bishop.
    Multiplied by one plus the number of our blocked pawns in center files.

    Returns:
        Penalty value
    """
    if square is None:
        return sum_squares(pos, bishop_pawns)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    if board_piece(pos, file_val, rank_val) != 'B':
        return 0

    # Bishop square color
    bishop_color = (file_val + rank_val) % 2

    # Count pawns on same color
    pawn_count = 0
    for x in range(8):
        for y in range(8):
            if board_piece(pos, x, y) == 'P' and (x + y) % 2 == bishop_color:
                pawn_count += 1

    # Count blocked pawns in center files (C, D, E, F = files 2-5)
    blocked_count = 0
    for x in range(2, 6):
        for y in range(8):
            if (board_piece(pos, x, y) == 'P' and
                board_piece(pos, x, y - 1) != 'X'):
                blocked_count += 1

    # Additional penalty if bishop not defended by pawn
    if pawn_attack(pos, square) == 0:
        blocked_count += 1

    return pawn_count * blocked_count


def long_diagonal_bishop(pos, square=None):
    """
    Bishop on long diagonal (a1-h8 or h1-a8).

    Returns:
        1 if on long diagonal, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, long_diagonal_bishop)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    if board_piece(pos, file_val, rank_val) != 'B':
        return 0

    # Check if on long diagonals
    if file_val == rank_val or file_val + rank_val == 7:
        return 1

    return 0


def rook_on_file(pos, square=None):
    """
    Rook on open or semi-open file.

    Returns:
        2 if on open file, 1 if on semi-open file, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, rook_on_file)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    if board_piece(pos, file_val, rank_val) != 'R':
        return 0

    has_own_pawn = False
    has_enemy_pawn = False

    for y in range(8):
        if board_piece(pos, file_val, y) == 'P':
            has_own_pawn = True
        if board_piece(pos, file_val, y) == 'p':
            has_enemy_pawn = True

    if not has_own_pawn:
        if not has_enemy_pawn:
            return 2  # Open file
        else:
            return 1  # Semi-open file

    return 0


def trapped_rook(pos, square=None):
    """
    Penalize rook when trapped by the king.

    Returns:
        1 if rook is trapped, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, trapped_rook)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    if board_piece(pos, file_val, rank_val) != 'R':
        return 0

    # Not trapped if on open/semi-open file
    if rook_on_file(pos, square) > 0:
        return 0

    # Not trapped if mobile
    if mobility(pos, square) > 3:
        return 0

    # Find king position
    king_sq = king_square(pos)
    if king_sq is None:
        return 0

    king_file = chess.square_file(king_sq)

    # Check if rook is trapped on same side as king
    if (king_file < 4) != (file_val < king_file):
        return 0

    return 1


def rook_on_queen_file(pos, square=None):
    """
    Rook on same file as enemy queen.

    Returns:
        1 if on queen file, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, rook_on_queen_file)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    if board_piece(pos, file_val, rank_val) != 'R':
        return 0

    # Check if enemy queen is on this file
    for y in range(8):
        if board_piece(pos, file_val, y) == 'q':
            return 1

    return 0


def weak_queen(pos, square=None):
    """
    Penalty if any relative pin or discovered attack against the queen.

    Returns:
        1 if queen is weak, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, weak_queen)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    if board_piece(pos, file_val, rank_val) != 'Q':
        return 0

    # Check for sliding piece attacks through one piece
    for dx, dy in [(1,0), (0,1), (-1,0), (0,-1), (1,1), (1,-1), (-1,1), (-1,-1)]:
        pieces_between = 0

        for d in range(1, 8):
            x = file_val + d * dx
            y = rank_val + d * dy

            if not (0 <= x < 8 and 0 <= y < 8):
                break

            piece = board_piece(pos, x, y)

            # Found enemy slider
            if piece == 'r' and (dx == 0 or dy == 0) and pieces_between == 1:
                return 1
            if piece == 'b' and dx != 0 and dy != 0 and pieces_between == 1:
                return 1

            if piece != 'X':
                pieces_between += 1
                if pieces_between > 1:
                    break

    return 0


def queen_infiltration(pos, square=None):
    """
    Queen on 7th/8th rank (or in enemy territory).

    Returns:
        Bonus value based on penetration depth
    """
    if square is None:
        return sum_squares(pos, queen_infiltration)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    if board_piece(pos, file_val, rank_val) != 'Q':
        return 0

    r = rank(pos, square)

    if r >= 7:
        return 2  # Queen on 7th or 8th rank
    elif r >= 6:
        return 1  # Queen on 6th rank

    return 0


def knight_on_queen(pos, square=None):
    """
    Knight attacking enemy queen.

    Returns:
        1 if attacking queen, 0 otherwise
    """
    if square is None:
        return sum_squares(pos, knight_on_queen)

    file_val = chess.square_file(square)
    rank_val = chess.square_rank(square)

    if board_piece(pos, file_val, rank_val) != 'N':
        return 0

    board = get_board(pos)
    attacks = board.attacks_mask(square)

    # Check if any attacked square has enemy queen
    for target_sq in chess.SQUARES:
        if attacks & chess.BB_SQUARES[target_sq]:
            target_file = chess.square_file(target_sq)
            target_rank = chess.square_rank(target_sq)
            if board_piece(pos, target_file, target_rank) == 'q':
                return 1

    return 0
