"""Auto-generated Python functions from Stockfish Evaluation Guide"""

import chess


# Main evaluation
def main_evaluation(pos) :
    mg = middle_game_evaluation(pos)
    eg = end_game_evaluation(pos)
    p = phase(pos), rule50 = rule50(pos)
    eg = eg * scale_factor(pos, eg) / 64
    v = (((mg * p + ((eg * (128 - p)) << 0)) / 128) << 0)
    if (arguments == 1) v = int(v / 16) * 16
    v += tempo(pos)
    v = (v * (100 - rule50) / 100) << 0
    return v


# Rank
def rank(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    return 8 - chess.square_rank(square)


# File
def file(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    return 1 + chess.square_file(square)


# Middle game evaluation
def middle_game_evaluation(pos, nowinnable) :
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
    if (not nowinnable) v += winnable_total_mg(pos, v)
    return v


# End game evaluation
def end_game_evaluation(pos, nowinnable) :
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
    if (not nowinnable) v += winnable_total_eg(pos, v)
    return v


# Phase
def phase(pos) :
    midgameLimit = 15258, endgameLimit  = 3915
    npm = non_pawn_material(pos) + non_pawn_material(colorflip(pos))
    npm = max(endgameLimit, min(npm, midgameLimit))
    return (((npm - endgameLimit) * 128) / (midgameLimit - endgameLimit)) << 0


# Attack
def attack(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    v = 0
    v += pawn_attack(pos, square)
    v += king_attack(pos, square)
    v += knight_attack(pos, square)
    v += bishop_xray_attack(pos, square)
    v += rook_xray_attack(pos, square)
    v += queen_attack(pos, square)
    return v


# Weak bonus
def weak_bonus(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    if (!weak_squares(pos, square)) return 0
    if (!king_ring(pos, square)) return 0
    return 1


# Weak squares
def weak_squares(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    if (attack(pos, square)) :
        pos2 = colorflip(pos)
        attack = attack(pos2, :x:chess.square_file(square),y:7-chess.square_rank(square))
        if (attack >= 2) return 0
        if (attack == 0) return 1
        if (king_attack(pos2, :x:chess.square_file(square),y:7-chess.square_rank(square)) or queen_attack(pos2, :x:chess.square_file(square),y:7-chess.square_rank(square))) return 1
    return 0


# Unsafe checks
def unsafe_checks(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    if (check(pos, square, 0) and safe_check(pos, None, 0) == 0) return 1
    if (check(pos, square, 1) and safe_check(pos, None, 1) == 0) return 1
    if (check(pos, square, 2) and safe_check(pos, None, 2) == 0) return 1
    return 0


# Tempo
def tempo(pos, square=None) :
    if (square != None) return 0
    return 28 * (pos.w ? 1 : -1)


# Mobility mg
def mobility_mg(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    return mobility_bonus(pos, square, True)


# Mobility eg
def mobility_eg(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    return mobility_bonus(pos, square, False)


# Piece value mg
def piece_value_mg(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    return piece_value_bonus(pos, square, True)


# Piece value eg
def piece_value_eg(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    return piece_value_bonus(pos, square, False)


# Psqt mg
def psqt_mg(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    return psqt_bonus(pos, square, True)


# Psqt eg
def psqt_eg(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    return psqt_bonus(pos, square, False)


# Imbalance total
def imbalance_total(pos, square=None) :
    v = 0
    v += imbalance(pos) - imbalance(colorflip(pos))
    v += bishop_pair(pos) - bishop_pair(colorflip(pos))
    return (v / 16) << 0


# Restricted
def restricted(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    if (attack(pos, square) == 0) return 0
    pos2 = colorflip(pos)
    if (!attack(pos2, :x:chess.square_file(square),y:7-chess.square_rank(square))) return 0
    if (pawn_attack(pos2, :x:chess.square_file(square),y:7-chess.square_rank(square)) > 0) return 0
    if (attack(pos2, :x:chess.square_file(square),y:7-chess.square_rank(square)) > 1 and attack(pos, square) == 1) return 0
    return 1


# Knight defender
def knight_defender(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    if (knight_attack(pos, square) and king_attack(pos, square)) return 1
    return 0


# Blockers for king
def blockers_for_king(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    if (pinned_direction(colorflip(pos), :x:chess.square_file(square),y:7-chess.square_rank(square))) return 1
    return 0


# Winnable total mg
def winnable_total_mg(pos, v) :
    if (v == None) v = middle_game_evaluation(pos, True)
    return (v > 0 ? 1 : v < 0 ? -1 : 0)
    * max(min(winnable(pos)+50, 0), -abs(v))


# Winnable total eg
def winnable_total_eg(pos, v) :
    if (v == None) v = end_game_evaluation(pos, True)
    return (v > 0 ? 1 : v < 0 ? -1 : 0)
    * max(winnable(pos), -abs(v))


# King danger
def king_danger(pos) :
    count = king_attackers_count(pos)
    weight = king_attackers_weight(pos)
    kingAttacks = king_attacks(pos)
    weak = weak_bonus(pos)
    unsafeChecks = unsafe_checks(pos)
    blockersForKing = blockers_for_king(pos)
    kingFlankAttack = flank_attack(pos)
    kingFlankDefense = flank_defense(pos)
    noQueen = (queen_count(pos) > 0 ? 0 : 1)
    v = count * weight
    +  69 * kingAttacks
    + 185 * weak
    - 100 * (knight_defender(colorflip(pos)) > 0)
    + 148 * unsafeChecks
    +  98 * blockersForKing
    -   4 * kingFlankDefense
    + int(3 * kingFlankAttack * kingFlankAttack / 8)
    - 873 * noQueen
    - ((6 * (shelter_strength(pos) - shelter_storm(pos)) / 8) << 0)
    + mobility_mg(pos) - mobility_mg(colorflip(pos))
    + 37
    +  ((772 * min(safe_check(pos, None, 3), 1.45)) << 0)
    + ((1084 * min(safe_check(pos, None, 2), 1.75)) << 0)
    +  ((645 * min(safe_check(pos, None, 1), 1.50)) << 0)
    +  ((792 * min(safe_check(pos, None, 0), 1.62)) << 0)
    if (v > 100) return v
    return 0


# King mg
def king_mg(pos) :
    v = 0
    kd = king_danger(pos)
    v -= shelter_strength(pos)
    v += shelter_storm(pos)
    v += (kd * kd / 4096) << 0
    v += 8 * flank_attack(pos)
    v += 17 * pawnless_flank(pos)
    return v


# King eg
def king_eg(pos) :
    v = 0
    v -= 16 * king_pawn_distance(pos)
    v += endgame_shelter(pos)
    v += 95 * pawnless_flank(pos)
    v += (king_danger(pos) / 16) << 0
    return v


# Weak queen protection
def weak_queen_protection(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    if (!weak_enemies(pos, square)) return 0
    if (!queen_attack(colorflip(pos), :x:chess.square_file(square),y:7-chess.square_rank(square))) return 0
    return 1


# Threats mg
def threats_mg(pos) :
    v = 0
    v += 69 * hanging(pos)
    v += king_threat(pos) > 0 ? 24 : 0
    v += 48 * pawn_push_threat(pos)
    v += 173 * threat_safe_pawn(pos)
    v += 60 * slider_on_queen(pos)
    v += 16 * knight_on_queen(pos)
    v += 7 * restricted(pos)
    v += 14 * weak_queen_protection(pos)
    for (x = 0; x < 8; x++) :
        for (y = 0; y < 8; y++) :
            s = :x:x,y:y
            v += [0,5,57,77,88,79,0][minor_threat(pos, s)]
            v += [0,3,37,42,0,58,0][rook_threat(pos, s)]
    return v


# Threats eg
def threats_eg(pos) :
    v = 0
    v += 36 * hanging(pos)
    v += king_threat(pos) > 0 ? 89 : 0
    v += 39 * pawn_push_threat(pos)
    v += 94 * threat_safe_pawn(pos)
    v += 18 * slider_on_queen(pos)
    v += 11 * knight_on_queen(pos)
    v += 7 * restricted(pos)
    for (x = 0; x < 8; x++) :
        for (y = 0; y < 8; y++) :
            s = :x:x,y:y
            v += [0,32,41,56,119,161,0][minor_threat(pos, s)]
            v += [0,46,68,60,38,41,0][rook_threat(pos, s)]
    return v


# Passed mg
def passed_mg(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    if (!passed_leverable(pos, square)) return 0
    v = 0
    v += [0,10,17,15,62,168,276][passed_rank(pos, square)]
    v += passed_block(pos, square)
    v -= 11 * passed_file(pos, square)
    return v


# Passed eg
def passed_eg(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    if (!passed_leverable(pos, square)) return 0
    v = 0
    v += king_proximity(pos, square)
    v += [0,28,33,41,72,177,260][passed_rank(pos, square)]
    v += passed_block(pos, square)
    v -= 8 * passed_file(pos, square)
    return v


# Pawns mg
def pawns_mg(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    v = 0
    if (doubled_isolated(pos, square)) v -= 11
    else if (isolated(pos, square)) v -= 5
    else if (backward(pos, square)) v -= 9
    v -= doubled(pos, square) * 11
    v += connected(pos, square) ?  connected_bonus(pos, square) : 0
    v -= 13 * weak_unopposed_pawn(pos, square)
    v += [0,-11,-3][blocked(pos, square)]
    return v


# Pawns eg
def pawns_eg(pos, square=None) :
    if (square == None) return sum_squares(pos, $$)
    v = 0
    if (doubled_isolated(pos, square)) v -= 56
    else if (isolated(pos, square)) v -= 15
    else if (backward(pos, square)) v -= 24
    v -= doubled(pos, square) * 56
    v += connected(pos, square) ?  connected_bonus(pos, square) * (rank(pos, square) - 3) / 4 << 0 : 0
    v -= 27 * weak_unopposed_pawn(pos, square)
    v -= 56 * weak_lever(pos, square)
    v += [0,-4,4][blocked(pos, square)]
    return v


# Rule50
def rule50(pos, square=None) :
    if (square != None) return 0
    return pos.m[0]

