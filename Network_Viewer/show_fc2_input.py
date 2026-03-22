"""
FEN을 입력받아 FC Layer 2의 입력 (FC1 + ClippedReLU 출력)을 히트맵으로 표시하는 스크립트
"""
import subprocess
import json
import argparse
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path


def get_fc2_input(stockfish_path, fen):
    """
    Stockfish에서 FC2 입력 (32개 뉴런)을 추출합니다.

    Args:
        stockfish_path: Stockfish 실행 파일 경로
        fen: 분석할 포지션의 FEN 문자열

    Returns:
        dict: {'bucket': int, 'fc2_input': list of 32 uint8 values}
    """
    try:
        # Stockfish 실행 (bufsize=0으로 즉시 플러시)
        process = subprocess.Popen(
            [stockfish_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,  # stderr를 stdout으로 병합
            text=True,
            bufsize=1  # 라인 버퍼링
        )

        # UCI 초기화
        process.stdin.write("uci\n")
        process.stdin.flush()

        # uciok 대기
        while True:
            line = process.stdout.readline()
            if not line:
                break
            if "uciok" in line:
                break

        # isready 전송 및 readyok 대기
        process.stdin.write("isready\n")
        process.stdin.flush()

        while True:
            line = process.stdout.readline()
            if not line:
                break
            if "readyok" in line:
                break

        # 포지션 설정 및 eval_fc2 명령
        process.stdin.write(f"position fen {fen}\n")
        process.stdin.write("eval_fc2\n")
        process.stdin.write("quit\n")
        process.stdin.flush()

        # 출력 수집
        output_lines = []
        while True:
            line = process.stdout.readline()
            if not line:
                break
            output_lines.append(line)

        # 프로세스 종료 대기
        process.wait(timeout=10)

        stdout = '\n'.join(output_lines)

        # JSON 파싱
        lines = stdout.split('\n')
        json_start_idx = None
        json_end_idx = None

        for i, line in enumerate(lines):
            if 'FC2_INPUT_JSON_START' in line:
                json_start_idx = i + 1
            elif 'FC2_INPUT_JSON_END' in line:
                json_end_idx = i
                break

        if json_start_idx is None or json_end_idx is None:
            raise ValueError("Could not find JSON output in Stockfish response")

        json_str = '\n'.join(lines[json_start_idx:json_end_idx])
        data = json.loads(json_str)

        return data

    except subprocess.TimeoutExpired:
        print("Error: Stockfish took too long to respond")
        return None
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return None


def plot_fc2_input_heatmap(fc2_input, bucket, eval_cp, fen, save_path):
    """
    FC2 입력을 히트맵으로 시각화합니다.

    Args:
        fc2_input: 32개 uint8 값의 리스트
        bucket: 사용된 버킷 번호 (0-7)
        eval_cp: NNUE 평가값 (centipawns)
        fen: 포지션 FEN
        save_path: 저장할 파일 경로
    """
    fc2_array = np.array(fc2_input, dtype=np.uint8)

    # 32개 뉴런을 4x8 그리드로 배치
    grid = fc2_array.reshape(4, 8)

    # Figure 생성
    fig = plt.figure(figsize=(20, 12))

    # 1. 히트맵 (4x8 그리드)
    ax1 = plt.subplot(2, 2, 1)
    im = ax1.imshow(grid, cmap='RdBu_r', aspect='auto', vmin=0, vmax=127)

    # 각 셀에 값 표시
    for i in range(4):
        for j in range(8):
            text = ax1.text(j, i, int(grid[i, j]),
                           ha="center", va="center", color="black", fontsize=8)

    ax1.set_title(f'FC Layer 2 Input (32 neurons as 4×8 grid)\nBucket: {bucket} | FEN: {fen[:50]}...',
                  fontsize=12, fontweight='bold')
    ax1.set_xlabel('Neuron Column')
    ax1.set_ylabel('Neuron Row')

    # 그리드 라인
    for i in range(5):
        ax1.axhline(i - 0.5, color='gray', linewidth=0.5, alpha=0.3)
    for i in range(9):
        ax1.axvline(i - 0.5, color='gray', linewidth=0.5, alpha=0.3)

    # Colorbar
    cbar = plt.colorbar(im, ax=ax1)
    cbar.set_label('Activation Value (0-127)', rotation=270, labelpad=20)

    # 2. 전체 뉴런 막대 그래프
    ax2 = plt.subplot(2, 2, 2)
    colors = ['red' if v > 64 else 'blue' for v in fc2_array]
    ax2.bar(range(32), fc2_array, color=colors, alpha=0.7)
    ax2.axhline(64, color='green', linestyle='--', label='Mid-value (64)')
    ax2.set_xlabel('Neuron Index')
    ax2.set_ylabel('Activation Value')
    ax2.set_title('All 32 Neurons (Bar Chart)', fontsize=12, fontweight='bold')
    ax2.legend()
    ax2.grid(axis='y', alpha=0.3)

    # 3. 상위/하위 뉴런
    ax3 = plt.subplot(2, 2, 3)
    num_top = 10
    sorted_indices = np.argsort(fc2_array)
    top_indices = sorted_indices[-num_top:][::-1]
    bottom_indices = sorted_indices[:num_top]

    y_pos_top = np.arange(num_top)
    y_pos_bottom = np.arange(num_top, num_top * 2)

    colors_top = ['red' if v > 64 else 'blue' for v in fc2_array[top_indices]]
    colors_bottom = ['red' if v > 64 else 'blue' for v in fc2_array[bottom_indices]]

    ax3.barh(y_pos_top, fc2_array[top_indices], color=colors_top, alpha=0.7)
    ax3.barh(y_pos_bottom, fc2_array[bottom_indices], color=colors_bottom, alpha=0.7)

    ax3.set_yticks(list(y_pos_top) + list(y_pos_bottom))
    ax3.set_yticklabels([f'N{i}' for i in top_indices] + [f'N{i}' for i in bottom_indices],
                        fontsize=9)

    ax3.axvline(64, color='green', linestyle='--', alpha=0.5)
    ax3.axhline(num_top - 0.5, color='black', linewidth=2, linestyle='--', alpha=0.5)
    ax3.set_xlabel('Activation Value')
    ax3.set_title(f'Top {num_top} and Bottom {num_top} Neurons', fontsize=12, fontweight='bold')
    ax3.grid(axis='x', alpha=0.3)

    # 4. 통계 정보
    ax4 = plt.subplot(2, 2, 4)
    ax4.axis('off')

    # eval_cp를 폰 단위로 변환 (부호에 따라 표시)
    eval_pawns = eval_cp / 100.0
    eval_sign = '+' if eval_cp >= 0 else ''

    stats_text = f"""
FC Layer 2 Input Statistics
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

NNUE Evaluation: {eval_sign}{eval_pawns:.2f} pawns ({eval_sign}{eval_cp} cp)
Total Neurons: 32
Bucket Used: {bucket} (Material: {2+bucket*4}-{5+bucket*4} pieces)

Activation Statistics:
  • Min:    {fc2_array.min():3d}
  • Max:    {fc2_array.max():3d}
  • Mean:   {fc2_array.mean():.2f}
  • Median: {np.median(fc2_array):.2f}
  • Std:    {fc2_array.std():.2f}

Distribution:
  • [0-32):    {np.sum(fc2_array < 32):2d} neurons ({np.sum(fc2_array < 32)/32*100:5.1f}%)
  • [32-64):   {np.sum((fc2_array >= 32) & (fc2_array < 64)):2d} neurons ({np.sum((fc2_array >= 32) & (fc2_array < 64))/32*100:5.1f}%)
  • [64-96):   {np.sum((fc2_array >= 64) & (fc2_array < 96)):2d} neurons ({np.sum((fc2_array >= 64) & (fc2_array < 96))/32*100:5.1f}%)
  • [96-127]:  {np.sum(fc2_array >= 96):2d} neurons ({np.sum(fc2_array >= 96)/32*100:5.1f}%)

Zero Neurons: {np.sum(fc2_array == 0):2d}
Max Neurons:  {np.sum(fc2_array == 127):2d}

Position: {fen}
"""

    ax4.text(0.1, 0.95, stats_text, transform=ax4.transAxes,
             fontsize=10, verticalalignment='top', family='monospace',
             bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Heatmap saved to {save_path}")
    else:
        plt.show()

    plt.close()


def main():
    parser = argparse.ArgumentParser(description='Visualize FC Layer 2 input from Stockfish NNUE')
    parser.add_argument('--stockfish', type=str,
                       default='../engine/stockfish/src/stockfish.exe',
                       help='Path to Stockfish executable')
    parser.add_argument('--fen', type=str,
                       default='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',
                       help='FEN string of the position')
    parser.add_argument('--output', type=str,
                       default='Network_Images/fc2_input_heatmap.png',
                       help='Output path for heatmap')

    args = parser.parse_args()

    print(f"Processing FEN: {args.fen}")
    print(f"Using Stockfish: {args.stockfish}")

    # FC2 입력 추출
    data = get_fc2_input(args.stockfish, args.fen)

    if data is None:
        print("Failed to extract FC2 input")
        return

    bucket = data['bucket']
    eval_cp = data.get('eval_cp', 0)  # eval_cp가 없으면 0으로 기본값
    fc2_input = data['fc2_input']

    print(f"Bucket: {bucket}")
    print(f"Eval: {eval_cp:+d} cp ({eval_cp/100.0:+.2f} pawns)")
    print(f"FC2 Input shape: {len(fc2_input)} neurons")
    print(f"Value range: [{min(fc2_input)}, {max(fc2_input)}]")

    # 히트맵 생성
    output_dir = Path(args.output).parent
    output_dir.mkdir(parents=True, exist_ok=True)

    plot_fc2_input_heatmap(fc2_input, bucket, eval_cp, args.fen, args.output)

    print("\n" + "="*70)
    print("DONE")
    print("="*70)


if __name__ == "__main__":
    main()
