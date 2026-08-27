"""A safe, replayable target for the Envcut quick start."""

import os
import sys

bad_mode = os.environ.get("BAD_MODE") == "strict"
bad_region = os.environ.get("REGION") == "west"
if bad_mode and bad_region:
    sys.stderr.write("configuration collision\n")
    raise SystemExit(17)

print("configuration accepted")
raise SystemExit(0)
