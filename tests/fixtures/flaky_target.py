import sys
from pathlib import Path

state_path = Path(sys.argv[1])
if state_path.exists():
    raise SystemExit(0)
state_path.write_text("seen", encoding="utf-8")
raise SystemExit(17)
