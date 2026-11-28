"""Project-wide constants. Import from here; don't hard-code paths, seeds or class names elsewhere."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "pothole_dataset.csv"   # frozen input: never edit
RAW = ROOT / "data" / "raw"                    # optional raw recordings for error-analysis traces
RESULTS = ROOT / "results"
MODELS = ROOT / "models"

SEED = 490
CLASSES = ["normal", "speed_bump", "pothole"]   # class order everywhere
HIT_CLASSES = ["speed_bump", "pothole"]

WINDOW_S = 2.5                 # window length (s)
STEP_S = 0.5                   # a new window every 0.5 s -> 120 windows per minute of driving
SAMPLE_HZ = 50
RECALL_TARGET = 0.8            # operating point for the "same recall" comparison

# columns that must never be model inputs
FORBIDDEN = ["row_id", "source", "fold", "t_start", "t_end", "label", "kmh", "v_p2p", "recording", "ambiguous"]

COLORS = {"normal": "#2a78d6", "speed_bump": "#1baf7a", "pothole": "#eb6834"}
