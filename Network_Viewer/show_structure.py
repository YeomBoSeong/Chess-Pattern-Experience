"""
Stockfish NNUE 네트워크 구조를 시각화하는 스크립트
"""
import subprocess
import re
import graphviz
import argparse
from pathlib import Path


def get_stockfish_network_info(stockfish_path):
    """
    Stockfish UCI에서 네트워크 정보를 추출합니다.
    Returns: {'big': (input, L1, L2, L3, output), 'small': (...)}
    """
    try:
        # Stockfish 실행
        process = subprocess.Popen(
            [stockfish_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        # UCI 명령어 전송 (eval 명령어로 네트워크 로딩 트리거)
        commands = "uci\nisready\nposition startpos\neval\nquit\n"
        stdout, _ = process.communicate(input=commands, timeout=10)

        # 엔진의 출력에서 네트워크 정보 파싱
        # 예: "info string NNUE evaluation using nn-1c0000000000.nnue (133MiB, (22528, 3072, 15, 32, 1))"
        networks = {}

        big_match = re.search(r'NNUE evaluation using (\S+\.nnue) \((\d+)MiB, \((\d+), (\d+), (\d+), (\d+), (\d+)\)\)', stdout)
        if big_match:
            networks['big'] = {
                'name': big_match.group(1),
                'size': int(big_match.group(2)),
                'arch': tuple(map(int, [big_match.group(3), big_match.group(4),
                                        big_match.group(5), big_match.group(6),
                                        big_match.group(7)]))
            }

        # Small network 찾기
        small_matches = re.findall(r'NNUE evaluation using (\S+\.nnue) \((\d+)MiB, \((\d+), (\d+), (\d+), (\d+), (\d+)\)\)', stdout)
        if len(small_matches) >= 2:
            match = small_matches[1]
            networks['small'] = {
                'name': match[0],
                'size': int(match[1]),
                'arch': tuple(map(int, [match[2], match[3], match[4], match[5], match[6]]))
            }

        return networks

    except subprocess.TimeoutExpired:
        print("Error: Stockfish took too long to respond")
        return None
    except Exception as e:
        print(f"Error running Stockfish: {e}")
        import traceback
        traceback.print_exc()
        return None


def visualize_nnue_structure(network_info, output_path, network_type='big'):
    """
    NNUE 네트워크 구조를 Graphviz로 시각화합니다.

    network_info: {'name': str, 'size': int, 'arch': (input, L1, L2, L3, output)}
    """
    if network_type not in network_info:
        print(f"Error: {network_type} network not found")
        return

    net = network_info[network_type]
    input_dim, accumulator_dim, L2, L3, output_dim = net['arch']

    print(f"\nGenerating {network_type.upper()} network visualization...")
    print(f"  Network: {net['name']}")
    print(f"  Size: {net['size']} MiB")
    print(f"  Architecture: {net['arch']}")

    # Graphviz 그래프 생성
    dot = graphviz.Digraph(comment=f'Stockfish NNUE {network_type.upper()} Network',
                          format='png',
                          engine='dot')
    dot.attr(rankdir='TB')  # Top to Bottom
    dot.attr('node', shape='box', style='rounded,filled', fontsize='10')
    dot.attr('edge', fontsize='9')

    # === 입력 레이어 ===
    dot.node('input',
             f'INPUT\nHalfKAv2_hm Features\n{input_dim} features',
             fillcolor='lightblue',
             fontsize='11',
             style='rounded,filled,bold')

    # === Feature Transformer ===
    dot.node('feature_transformer',
             f'Feature Transformer\n(Sparse Matrix)\n{input_dim} → {accumulator_dim}',
             fillcolor='lightgreen')

    # === Accumulator (두 perspective) ===
    with dot.subgraph(name='cluster_accumulator') as acc:
        acc.attr(label='Accumulator (Two Perspectives)', fontsize='12', style='dashed')
        acc.node('acc_white',
                 f'White Perspective\nAccumulator\n{accumulator_dim} neurons\n(int16)',
                 fillcolor='wheat')
        acc.node('acc_black',
                 f'Black Perspective\nAccumulator\n{accumulator_dim} neurons\n(int16)',
                 fillcolor='wheat')

    # === Layer 0: Affine Transform + Activations ===
    dot.node('fc0',
             f'FC Layer 0\n{accumulator_dim} → {L2}',
             fillcolor='lightblue')

    with dot.subgraph(name='cluster_activation0') as act0:
        act0.attr(label='Dual Activation', fontsize='10', style='dotted')
        act0.node('sqr_relu',
                  f'SqrClippedReLU\n{L2} neurons',
                  fillcolor='lightgreen')
        act0.node('relu',
                  f'ClippedReLU\n{L2} neurons',
                  fillcolor='lightgreen')

    # === Concatenation ===
    dot.node('concat',
             f'Concatenate\n{L2} + {L2} = {L2*2}',
             fillcolor='plum')

    # === Layer 1: FC + Activation ===
    dot.node('fc1',
             f'FC Layer 1\n{L2*2} → {L3}',
             fillcolor='lightblue')

    dot.node('act1',
             f'ClippedReLU\n{L3} neurons',
             fillcolor='lightgreen')

    # === Layer 2: FC (Output) ===
    dot.node('fc2',
             f'FC Layer 2\n{L3} → {output_dim}',
             fillcolor='lightblue')

    # === PSQT (Piece-Square Table) ===
    dot.node('psqt',
             f'PSQT\n(Material Evaluation)\n8 buckets',
             fillcolor='lightyellow')

    # === Final Output ===
    dot.node('output',
             f'OUTPUT\nEvaluation Score\n(centipawns)',
             fillcolor='lightcoral',
             fontsize='11',
             style='rounded,filled,bold')

    # === 엣지 (연결) ===
    dot.edge('input', 'feature_transformer')
    dot.edge('feature_transformer', 'acc_white', label='White side')
    dot.edge('feature_transformer', 'acc_black', label='Black side')

    dot.edge('acc_white', 'fc0', label='Side to move')
    dot.edge('acc_black', 'fc0', label='(alternating)', style='dashed')

    dot.edge('fc0', 'sqr_relu')
    dot.edge('fc0', 'relu')

    dot.edge('sqr_relu', 'concat', label='First half')
    dot.edge('relu', 'concat', label='Second half')

    dot.edge('concat', 'fc1')
    dot.edge('fc1', 'act1')
    dot.edge('act1', 'fc2')

    # PSQT branch
    dot.edge('feature_transformer', 'psqt', style='dashed', label='Material')

    # Final output
    dot.edge('fc2', 'output', label='Positional')
    dot.edge('psqt', 'output', label='Material')

    # 저장
    output_file = Path(output_path).stem
    output_dir = Path(output_path).parent
    output_dir.mkdir(parents=True, exist_ok=True)

    dot.render(output_file, directory=output_dir, cleanup=True)
    print(f"Saved to {output_path}")


def main():
    parser = argparse.ArgumentParser(description='Visualize Stockfish NNUE network structure')
    parser.add_argument('--stockfish', type=str,
                       default='../engine/stockfish/stockfish-windows-x86-64-avx2.exe',
                       help='Path to Stockfish executable')
    parser.add_argument('--output-big', type=str,
                       default='Network_Images/nnue_big_network.png',
                       help='Output path for big network visualization')
    parser.add_argument('--output-small', type=str,
                       default='Network_Images/nnue_small_network.png',
                       help='Output path for small network visualization')

    args = parser.parse_args()

    # Network_Images 폴더 생성
    output_dir = Path(args.output_big).parent
    output_dir.mkdir(parents=True, exist_ok=True)

    # Stockfish에서 네트워크 정보 가져오기
    print("Extracting network information from Stockfish...")
    stockfish_path = Path(__file__).parent / args.stockfish
    network_info = get_stockfish_network_info(str(stockfish_path))

    if not network_info:
        print("Failed to extract network information")
        return

    print(f"\nFound {len(network_info)} network(s):")
    for net_type, info in network_info.items():
        print(f"  {net_type.upper()}: {info['name']} - {info['arch']}")

    # Big network 시각화
    if 'big' in network_info:
        try:
            visualize_nnue_structure(network_info, args.output_big, 'big')
        except Exception as e:
            print(f"Error visualizing big network: {e}")
            import traceback
            traceback.print_exc()

    # Small network 시각화
    if 'small' in network_info:
        try:
            visualize_nnue_structure(network_info, args.output_small, 'small')
        except Exception as e:
            print(f"Error visualizing small network: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "="*70)
    print("DONE")
    print("="*70)


if __name__ == "__main__":
    main()
