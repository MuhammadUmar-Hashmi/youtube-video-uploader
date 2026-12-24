import subprocess
import sys
from prepare import PACK
from quality import preflight


def render(folder, progress, test=False):
    from static_ffmpeg import add_paths
    add_paths()
    capture = ["node", "tools/capture.mjs"]
    steps = [
        ("Narrating", [sys.executable, PACK / "scripts/voice.py", "."]),
        ("Aligning captions", [sys.executable, PACK / "scripts/words.py", "."]),
        ("Checking scenes", capture + ["check"]),
        ("Timing effects", capture + ["cues"]),
        ("Mixing sound", [sys.executable, "tools/mix.py", "."]),
        ("Building storyboard", capture + ["sheet", "review/all.jpg", "0.5", "10"]),
        ("Rendering", capture + ["video", "renders/new.mp4"] +
         (["2", "6", "--draft"] if test else [])),
        ("Verifying", ["ffmpeg", "-v", "error", "-xerror", "-i", "renders/new.mp4",
                       "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"])
    ]
    if (folder/"audio.json").exists():
        import soundtrack
        for name in ("voice","music","effects"):
            if not (folder/(name+".wav")).exists():
                raise ValueError("Missing "+name+" track.")
        steps[:2]=[("Aligning recorded narration",[sys.executable, PACK/"scripts/words.py",".","--audio","voice.wav"])]
        steps=[(label,None if label=="Mixing sound" else args) for label,args in steps]
    with (folder / "render.log").open("w", encoding="utf8") as log:
        for label, args in steps:
            progress(label)
            if args is None:
                soundtrack.mix(folder)
                continue
            result = subprocess.run(args, cwd=folder, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, encoding="utf8", errors="replace")
            log.write(result.stdout)
            log.flush()
            if result.returncode or (label == "Checking scenes" and "CHECK OK" not in result.stdout):
                raise ValueError(f"{label} failed. See {folder.name}/render.log")
    if not test:
        progress("Checking narration, captions and video")
        preflight(folder, "renders/new.mp4")
    (folder / "renders/new.mp4").replace(folder / "video.mp4")
