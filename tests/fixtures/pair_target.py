import os
import sys

if os.environ.get("BAD_MODE") == "strict" and os.environ.get("REGION") == "west":
    sys.stderr.write("pair-failure")
    raise SystemExit(17)
raise SystemExit(0)
