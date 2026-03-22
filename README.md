# Description

This is the project that investigates values inside of stockfish network to find new strategic pattern. In this project, I attempted to analyze the common characteristics of positions where the input values (32 nodes) of the FC2 layer exceed a certain threshold.


# Structure

```
Chess_Pattern_Explorer/
│
├── Network_Viewer/              # Show network structure of stockfish and input values of fc2 layer
│   │
│   ├── show_structure.py        # Show network structure of stockfish
│   │   ├── get_stockfish_network_info()
│   │   │   └── Get network information from stockfish output
│   │   └── visualize_nnue_structure()
│   │       └── Visualize network
│   │
│   └── show_fc2_input.py        # Show input values of fc2 layer of stockfish
│       ├── get_fc2_input()
│       │   └── Get input values of fc2 layer from specific chess position.
│       │       I added custom UCI command that show input values of fc2 layer.
│       │       I modified uci.cpp, engine.h, engine.cpp in engine/stockfish/src.
│       │       I added "eval_fc2" UCI command in uci.cpp, added declaration of
│       │       trace_fc2_input(). In engine.cpp, trace_fc2_input() get input
│       │       values using trace_evaluate(), which is already built and returns
│       │       input or output values of layers.
│       │
│       └── plot_fc2_input_heatmap()
│           └── Visualize input values
│
├── Pattern_Extractor/
│   └── traditional_evaluation.py
|       └── Definitions of traditinal evaluation functions.
│           Check https://hxim.github.io/Stockfish-Evaluation-Guide/ .
│
└── engine/                      # stockfish engine
    └── stockfish/               # Modified Stockfish engine
        └── src/                 # Source code with custom UCI commands
            ├── uci.cpp          # [MODIFIED] Added "eval_fc2" command
            ├── engine.h         # [MODIFIED] Added trace_fc2_input() declaration
            └── engine.cpp       # [MODIFIED] Implemented FC2 extraction logic
```