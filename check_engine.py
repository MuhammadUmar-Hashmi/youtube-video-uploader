"""Windows-compatible smoke test using a fresh directory per run."""
import shutil
import secrets
from prepare import PACK, ROOT
from render import render

if __name__ == "__main__":
    base = ROOT / ".checks"
    base.mkdir(exist_ok=True)
    dest = base / secrets.token_hex(4)
    print(dest, flush=True)
    failed = []
    for style in sorted((PACK / "styles").iterdir()):
        if not (style / "example").is_dir():
            continue
        folder = shutil.copytree(style / "example", dest / style.name)
        for name in ["review", "renders"]:
            (folder / name).mkdir(exist_ok=True)
        try:
            render(folder, lambda msg: print(style.name, msg, flush=True), test=True)
        except Exception as exc:
            print(exc, flush=True)
            failed.append(style.name)
    if failed or len(list(base.joinpath(dest).glob("*/video.mp4"))) < 6:
        raise SystemExit(f"Failed or missing styles {failed}")
    print("SELFTEST PASSED")
