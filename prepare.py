import os, subprocess, sys, shutil
from pathlib import Path
from static_ffmpeg import add_paths

ROOT = Path(__file__).resolve().parent
PACK = Path(os.getenv("SHORTS_PACK", ROOT.parent / "faceless-shorts")).resolve()
os.environ.setdefault("FACELESS_HOME", str(ROOT / ".models"))
os.environ.setdefault("HF_HOME", str(ROOT / ".models" / "hf"))
os.environ.setdefault("PYTHONUTF8", "1")

if __name__ == "__main__":
    add_paths()
    for tool in ["node", "ffmpeg", "ffprobe"]:
        print(tool, shutil.which(tool), flush=True)
        assert shutil.which(tool)
    subprocess.run([sys.executable, PACK / "scripts/voice.py", "--download"], check=True)
    from faster_whisper import WhisperModel
    WhisperModel("small.en", device="cpu", compute_type="int8")
    print("All set")
