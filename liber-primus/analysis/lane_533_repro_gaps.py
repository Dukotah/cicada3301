"""Re-run lane 503's own gaps mode at sixteen / 1024 restarts, into a separate file, to test whether K-INST-161 reproduces."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_503_em_climb as l503  # noqa: E402

out = {}
l503.PATH = os.path.join(HERE, "lane_533_repro_gaps.json")
rc = l503.mode_gaps(out, [16], 1024)
print(json.dumps(out, indent=2, sort_keys=True))
sys.exit(rc)
