import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NODE = r"C:\Program Files\nodejs\node.exe"
VITE = ROOT / "node_modules" / "vite" / "bin" / "vite.js"

process = subprocess.Popen(
    [NODE, str(VITE), "--host", "127.0.0.1"],
    cwd=ROOT,
    stdin=subprocess.PIPE,
)
try:
    sys.exit(process.wait())
except KeyboardInterrupt:
    process.terminate()
    sys.exit(0)
