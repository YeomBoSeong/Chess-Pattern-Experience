"""
FEN 파일을 읽어 FC2 입력값에 따라 포지션을 분류하는 스크립트
FC2 입력값(32개)이 100 이상인 경우 해당 인덱스의 텍스트 파일에 FEN을 기록
"""
import subprocess
import json
from pathlib import Path


def start_stockfish(stockfish_path):
    """
    Stockfish 프로세스를 시작하고 초기화합니다.

    Args:
        stockfish_path: Stockfish 실행 파일 경로

    Returns:
        subprocess.Popen: 초기화된 Stockfish 프로세스, 또는 None (실패 시)
    """
    try:
        # Stockfish 실행
        process = subprocess.Popen(
            [stockfish_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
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

        return process

    except Exception as e:
        print(f"Error starting Stockfish: {e}")
        return None


def get_fc2_input_from_process(process, fen):
    """
    실행 중인 Stockfish 프로세스에서 FC2 입력 (32개 뉴런)을 추출합니다.

    Args:
        process: 실행 중인 Stockfish 프로세스
        fen: 분석할 포지션의 FEN 문자열

    Returns:
        list: 32개 FC2 입력값 (uint8), 또는 None (실패 시)
    """
    try:
        # 포지션 설정 및 eval_fc2 명령
        process.stdin.write(f"position fen {fen}\n")
        process.stdin.write("eval_fc2\n")
        process.stdin.flush()

        # 출력 수집 (FC2_INPUT_JSON_END까지)
        output_lines = []
        json_started = False
        json_ended = False

        while not json_ended:
            line = process.stdout.readline()
            if not line:
                break

            output_lines.append(line)

            if 'FC2_INPUT_JSON_START' in line:
                json_started = True
            elif 'FC2_INPUT_JSON_END' in line:
                json_ended = True
                break

        if not json_started or not json_ended:
            return None

        # JSON 파싱
        json_start_idx = None
        json_end_idx = None

        for i, line in enumerate(output_lines):
            if 'FC2_INPUT_JSON_START' in line:
                json_start_idx = i + 1
            elif 'FC2_INPUT_JSON_END' in line:
                json_end_idx = i
                break

        if json_start_idx is None or json_end_idx is None:
            return None

        json_str = '\n'.join(output_lines[json_start_idx:json_end_idx])
        data = json.loads(json_str)

        return data['fc2_input']

    except Exception as e:
        print(f"Error processing FEN '{fen}': {e}")
        return None


def classify_fens(fen_file, stockfish_path, results_dir, threshold=100):
    """
    FEN 파일을 읽어 FC2 입력값에 따라 분류합니다.

    Args:
        fen_file: FEN이 저장된 텍스트 파일 경로
        stockfish_path: Stockfish 실행 파일 경로
        results_dir: 결과를 저장할 디렉토리
        threshold: 분류 기준값 (default: 100)
    """
    # results 디렉토리 생성
    results_path = Path(results_dir)
    results_path.mkdir(parents=True, exist_ok=True)

    # 1.txt ~ 32.txt 파일 초기화 (기존 내용 삭제)
    print("Initializing result files...")
    for i in range(1, 33):
        result_file = results_path / f"{i}.txt"
        with open(result_file, 'w') as f:
            pass  # 빈 파일 생성

    print(f"Reading FENs from {fen_file}...")

    # FEN 파일 읽기
    with open(fen_file, 'r') as f:
        fens = [line.strip() for line in f if line.strip()]

    total_fens = len(fens)
    print(f"Total FENs to process: {total_fens:,}")
    print(f"Threshold: {threshold}")
    print(f"Stockfish: {stockfish_path}")
    print(f"Results directory: {results_dir}")
    print("-" * 60)

    # Stockfish 시작 (한 번만)
    print("Starting Stockfish...")
    stockfish_process = start_stockfish(stockfish_path)

    if stockfish_process is None:
        print("Error: Failed to start Stockfish")
        return

    print("Stockfish started successfully!")
    print("-" * 60)

    # 통계
    processed = 0
    skipped = 0
    classified = 0

    try:
        # 각 FEN 처리
        for idx, fen in enumerate(fens, 1):
            # 진행률 표시 (10000개마다)
            if idx % 10000 == 0:
                progress = (idx / total_fens) * 100
                print(f"Progress: {progress:.2f}% | Processed: {idx:,}/{total_fens:,} | Classified: {classified:,} | Skipped: {skipped:,}")

            # FC2 입력값 추출 (기존 프로세스 재사용)
            fc2_input = get_fc2_input_from_process(stockfish_process, fen)

            if fc2_input is None:
                skipped += 1
                continue

            processed += 1

            # 100 이상인 값들의 인덱스 찾기
            high_value_indices = []
            for i, value in enumerate(fc2_input):
                if value >= threshold:
                    high_value_indices.append(i + 1)  # 1-based indexing

            # 해당 파일들에 FEN 기록
            if high_value_indices:
                classified += 1
                for index in high_value_indices:
                    result_file = results_path / f"{index}.txt"
                    with open(result_file, 'a') as f:
                        f.write(fen + '\n')

    finally:
        # Stockfish 종료
        print("\nClosing Stockfish...")
        try:
            stockfish_process.stdin.write("quit\n")
            stockfish_process.stdin.flush()
            stockfish_process.wait(timeout=5)
        except:
            stockfish_process.kill()
        print("Stockfish closed.")

    print("-" * 60)
    print(f"Classification complete!")
    print(f"Total FENs: {total_fens:,}")
    print(f"Processed: {processed:,}")
    print(f"Skipped (errors): {skipped:,}")
    print(f"Classified (at least one value >= {threshold}): {classified:,}")
    print(f"Not classified (all values < {threshold}): {processed - classified:,}")
    print(f"\nResults saved to: {results_dir}")

    # 각 파일별 FEN 개수 출력
    print("\nFENs per neuron:")
    for i in range(1, 33):
        result_file = results_path / f"{i}.txt"
        with open(result_file, 'r') as f:
            count = sum(1 for _ in f)
        if count > 0:
            print(f"  Neuron {i:2d}: {count:,} FENs")


if __name__ == "__main__":
    # 경로 설정
    project_root = Path(__file__).parent.parent
    fen_file = project_root / "Position_Classification" / "fen.txt"
    stockfish_path = project_root / "engine" / "stockfish" / "src" / "stockfish.exe"
    results_dir = project_root / "Position_Classification" / "results"

    # 파일 존재 확인
    if not fen_file.exists():
        print(f"Error: FEN file not found at {fen_file}")
        exit(1)

    if not stockfish_path.exists():
        print(f"Error: Stockfish not found at {stockfish_path}")
        exit(1)

    # 분류 실행
    classify_fens(
        fen_file=fen_file,
        stockfish_path=stockfish_path,
        results_dir=results_dir,
        threshold=100
    )

    print("\nDone!")
