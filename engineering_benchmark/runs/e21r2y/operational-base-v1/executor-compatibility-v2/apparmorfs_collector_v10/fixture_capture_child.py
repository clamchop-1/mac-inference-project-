"""Local host-only child used to audit r2 capture admission behavior."""
import pathlib
import sys

marker = pathlib.Path(sys.argv[1])
if sys.argv[2] == "gate":
    sys.stdout.write("\nCAPTURE_PRIVATE_DONE_V4\n")
    sys.stdout.flush()
marker.write_text("COLLECTOR_EXECUTED\n", encoding="ascii")
sys.stdout.write("COMPAT_COLLECTION_EXIT=0 MOUNT_EXIT=0\n")
sys.stdout.flush()
