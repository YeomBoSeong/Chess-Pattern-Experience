from pathlib import Path

# dic = meaningful informations. (value,index)
# data_num = numbers of data
dic = {}
for i in range(32):
    dic[i+1] = []
data_num = []

# make data_num
project_root = Path(__file__).parent.parent
results_dir = project_root / "Position_Classification" / "results"
txt_files = []
for i in range(1, 33):
    txt_files.append(results_dir / f"{i}.txt")
for txt_file in txt_files:
    with open(txt_file,'r') as file:
        lines = file.readlines()
        data_num.append(len(lines))

# find meaningful informations and store to dic
dir = project_root / "Pattern_Extractor" / "result.txt"
with open(dir,'r') as result_file:
    lines = result_file.readlines()
for i in range(32):
    vec = list(map(float,lines[i].strip().split()))
    #position & attack & relation features and eval features have different scales.
    position_features = vec[0:768]      # 0-767
    attack_features = vec[768:1536]     # 768-1535
    relation_features = vec[1536:1680]  # 1536-1679
    eval_features = vec[1680:]          # 1680-1699

    # Position features: >= 0.95 (almost always present)
    for j in range(768):
        if position_features[j] >= 0.95:
            dic[i+1].append((j, position_features[j]))

    # Attack features: >= 0.95 (almost always attacking)
    for j in range(768):
        if attack_features[j] >= 0.95:
            dic[i+1].append((768+j, attack_features[j]))

    # Relation features: >= 1.5 (higher threshold for counts)
    for j in range(144):
        if relation_features[j] >= 1.5:
            dic[i+1].append((1536+j, relation_features[j]))

    for k in range(20):
        # According to stockfish evaluation guide,
        # output of main evaluation is 208 -> 1 pawn .
        # https://hxim.github.io/Stockfish-Evaluation-Guide/
        one_pawn = 208
        if abs(eval_features[k])/208 > 1:
            dic[i+1].append((k+1681,eval_features[k]/208))
#printing
output_dir = project_root / "Pattern_Extractor/outcome_interpretation.txt"
with open(output_dir, 'w') as file:
    for i in range(32):
        st = str(i+1)
        st = st + ": "
        st = st + "datas: " + str(data_num[i]) + ", high values: "
        for e in dic[i+1]:
            st = st + str(e) + " "
        file.write(st + '\n')  # 각 줄마다 줄바꿈 추가
