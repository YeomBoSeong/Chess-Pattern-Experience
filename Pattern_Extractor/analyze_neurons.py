"""
Analyze FC2 neurons from outcome_interpretation.txt and generate explanations
"""
from pathlib import Path
import re

def interpret_index(idx):
    """Convert feature index to human-readable description"""
    position = (0, 767)
    attack = (768, 1535)
    relation = (1536, 1679)
    eval_feat = (1680, 1699)

    if position[0] <= idx <= position[1]:
        piece_idx = idx // 64
        square = idx % 64
        pieces = ['White Pawn', 'White Knight', 'White Bishop', 'White Rook', 'White Queen', 'White King',
                  'Black Pawn', 'Black Knight', 'Black Bishop', 'Black Rook', 'Black Queen', 'Black King']
        rank = square // 8
        file = square % 8
        file_names = 'abcdefgh'
        return f"Position: {pieces[piece_idx]} on {file_names[file]}{rank+1}"

    elif attack[0] <= idx <= attack[1]:
        idx_adj = idx - 768
        piece_idx = idx_adj // 64
        square = idx_adj % 64
        pieces = ['White Pawn', 'White Knight', 'White Bishop', 'White Rook', 'White Queen', 'White King',
                  'Black Pawn', 'Black Knight', 'Black Bishop', 'Black Rook', 'Black Queen', 'Black King']
        rank = square // 8
        file = square % 8
        file_names = 'abcdefgh'
        return f"Attack: {pieces[piece_idx]} attacks {file_names[file]}{rank+1}"

    elif relation[0] <= idx <= relation[1]:
        idx_adj = idx - 1536
        attacker = idx_adj // 12
        target = idx_adj % 12
        pieces = ['WPawn', 'WKnight', 'WBishop', 'WRook', 'WQueen', 'WKing',
                  'BPawn', 'BKnight', 'BBishop', 'BRook', 'BQueen', 'BKing']
        return f"Relation: {pieces[attacker]} → {pieces[target]}"

    else:
        idx_adj = idx - 1680
        evals = ['PieceVal_MG', 'PSQT_MG', 'Imbalance', 'Pawns_MG', 'Pieces_MG', 'Mobility_MG',
                'Threats_MG', 'Passed_MG', 'Space', 'King_MG', 'Winnable_MG',
                'PieceVal_EG', 'PSQT_EG', 'Pawns_EG', 'Pieces_EG', 'Mobility_EG',
                'Threats_EG', 'Passed_EG', 'King_EG', 'Winnable_EG']
        return f"Eval: {evals[idx_adj]}"

def categorize_features(features):
    """Categorize features by type"""
    position_feats = []
    attack_feats = []
    relation_feats = []
    eval_feats = []

    for idx, value in features:
        if 0 <= idx <= 767:
            position_feats.append((idx, value))
        elif 768 <= idx <= 1535:
            attack_feats.append((idx, value))
        elif 1536 <= idx <= 1679:
            relation_feats.append((idx, value))
        else:
            eval_feats.append((idx, value))

    return position_feats, attack_feats, relation_feats, eval_feats

def analyze_neuron(neuron_num, data_count, features):
    """Analyze a single neuron and generate explanation"""
    pos_feats, atk_feats, rel_feats, eval_feats = categorize_features(features)

    lines = []
    lines.append(f"{'='*80}")
    lines.append(f"NEURON {neuron_num}")
    lines.append(f"{'='*80}")
    lines.append(f"Data count: {data_count:,} positions")
    lines.append("")

    # Position features
    if pos_feats:
        lines.append("Position Features:")
        for idx, val in pos_feats[:10]:  # Top 10
            lines.append(f"  [{idx:4d}] {val:.3f} - {interpret_index(idx)}")
        lines.append("")

    # Attack features
    if atk_feats:
        lines.append("Attack Features:")
        for idx, val in atk_feats[:10]:
            lines.append(f"  [{idx:4d}] {val:.3f} - {interpret_index(idx)}")
        lines.append("")

    # Relation features (most important)
    if rel_feats:
        lines.append("Relation Features (Piece Interactions):")
        for idx, val in rel_feats[:15]:
            lines.append(f"  [{idx:4d}] {val:.3f} - {interpret_index(idx)}")
        lines.append("")

    # Eval features
    if eval_feats:
        lines.append("Evaluation Features:")
        for idx, val in eval_feats:
            lines.append(f"  [{idx:4d}] {val:+.3f} - {interpret_index(idx)}")
        lines.append("")

    # Analysis summary
    lines.append("PATTERN ANALYSIS:")
    lines.append(generate_pattern_summary(neuron_num, data_count, pos_feats, atk_feats, rel_feats, eval_feats))
    lines.append("")

    return '\n'.join(lines)

def generate_pattern_summary(neuron_num, data_count, pos_feats, atk_feats, rel_feats, eval_feats):
    """Generate human-readable pattern summary"""
    summary = []

    # Frequency analysis
    if data_count > 50000:
        summary.append("- Very common pattern (>50K positions)")
    elif data_count > 20000:
        summary.append("- Common pattern (>20K positions)")
    elif data_count > 5000:
        summary.append("- Moderately common pattern")
    elif data_count > 1000:
        summary.append("- Uncommon pattern")
    else:
        summary.append("- Rare pattern (<1K positions)")

    # Relation pattern analysis
    if rel_feats:
        knight_related = [f for idx, val in rel_feats if (idx - 1536) % 12 in [1, 7]]  # Target is Knight
        if len(knight_related) > 5:
            summary.append("- Strong focus on Knight interactions")

        # Check which piece type is most involved
        piece_types = {}
        for idx, val in rel_feats:
            target = (idx - 1536) % 12
            piece_names = ['Pawn', 'Knight', 'Bishop', 'Rook', 'Queen', 'King']
            piece_type = piece_names[target % 6]
            piece_types[piece_type] = piece_types.get(piece_type, 0) + val

        if piece_types:
            top_piece = max(piece_types.items(), key=lambda x: x[1])
            summary.append(f"- Primary piece interaction: {top_piece[0]}")

    # Eval features analysis
    if eval_feats:
        for idx, val in eval_feats:
            idx_adj = idx - 1680
            evals = ['PieceVal_MG', 'PSQT_MG', 'Imbalance', 'Pawns_MG', 'Pieces_MG', 'Mobility_MG',
                    'Threats_MG', 'Passed_MG', 'Space', 'King_MG', 'Winnable_MG',
                    'PieceVal_EG', 'PSQT_EG', 'Pawns_EG', 'Pieces_EG', 'Mobility_EG',
                    'Threats_EG', 'Passed_EG', 'King_EG', 'Winnable_EG']
            eval_name = evals[idx_adj]

            if abs(val) > 2.0:
                summary.append(f"- Very high {eval_name}: {val:+.2f}")
            elif abs(val) > 1.0:
                summary.append(f"- Notable {eval_name}: {val:+.2f}")

    # Attack pattern analysis
    if atk_feats:
        # Check for castling patterns
        castling_squares = []
        for idx, val in atk_feats:
            idx_adj = idx - 768
            square = idx_adj % 64
            rank = square // 8
            file = square % 8
            file_names = 'abcdefgh'
            square_name = f"{file_names[file]}{rank+1}"

            # Kingside castling indicators
            if square_name in ['g1', 'h1', 'f1', 'g8', 'h8', 'f8'] and val > 0.9:
                castling_squares.append(square_name)

        if len(castling_squares) >= 2:
            summary.append(f"- Castling structure detected: {', '.join(castling_squares)}")

    return '\n'.join(summary)

def main():
    project_root = Path(__file__).parent.parent
    input_file = project_root / "Pattern_Extractor" / "outcome_interpretation.txt"
    output_file = project_root / "Pattern_Extractor" / "llm_explanation.txt"

    # Parse input file
    with open(input_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    all_analyses = []
    all_analyses.append("="*80)
    all_analyses.append("FC2 LAYER NEURON ANALYSIS")
    all_analyses.append("Stockfish NNUE Pattern Interpretation")
    all_analyses.append("="*80)
    all_analyses.append("")
    all_analyses.append("This file contains automated analysis of what each FC2 neuron detects.")
    all_analyses.append("Each neuron activates (value >= 100) for specific chess position patterns.")
    all_analyses.append("")

    # Process each neuron
    for line in lines:
        if not line.strip():
            continue

        # Parse line: "N: datas: X, high values: (idx, val) (idx, val) ..."
        match = re.match(r'(\d+): datas: (\d+), high values: (.+)', line)
        if not match:
            continue

        neuron_num = int(match.group(1))
        data_count = int(match.group(2))
        values_str = match.group(3)

        # Parse feature tuples
        features = []
        for pair_match in re.finditer(r'\((\d+),\s*([-\d.]+)\)', values_str):
            idx = int(pair_match.group(1))
            val = float(pair_match.group(2))
            features.append((idx, val))

        # Sort by value (descending)
        features.sort(key=lambda x: abs(x[1]), reverse=True)

        # Generate analysis
        analysis = analyze_neuron(neuron_num, data_count, features)
        all_analyses.append(analysis)

    # Write output
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(all_analyses))

    print(f"Analysis complete! Written to {output_file}")
    print(f"Analyzed {len(lines)} neurons")

if __name__ == "__main__":
    main()
