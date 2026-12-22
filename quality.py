"""Preflight for locally narrated vertical projects, before any automatic upload."""
import json
from pathlib import Path
import subprocess
import wave
from static_ffmpeg import add_paths


def validate_timing(lines, words, duration):
    if not lines or not words:
        raise ValueError("Missing script or captions.")
    previous = -1
    covered = set()
    for word in words:
        start, end, index = word["s"], word["e"], word["line"]
        if not (previous <= start <= end <= duration + .25 and start >= 0 and 0 <= index < len(lines)):
            raise ValueError("Check caption timing and scene numbers.")
        previous = start
        covered.add(index)
    if covered != set(range(len(lines))):
        raise ValueError("One or more scenes have no timed captions.")


def preflight(folder, filename="video.mp4"):
    add_paths()
    folder = Path(folder)
    movie = folder / filename
    def read(name):
        return json.loads((folder / name).read_text(encoding="utf8"))
    result = subprocess.run(["ffprobe","-v","error","-show_streams","-of","json",str(movie)],
                            check=True,capture_output=True)
    streams = json.loads(result.stdout)["streams"]
    video = next((s for s in streams if s["codec_type"]=="video"), {})
    sound = next((s for s in streams if s["codec_type"]=="audio"), {})
    if (video.get("width"), video.get("height")) != (1080,1920) or not sound:
        raise ValueError("Expected a vertical 1080p video with sound.")
    duration = float(video["duration"])
    if abs(duration-float(sound["duration"]))>.25 or abs(duration-read("data/lines.json")["duration"])>.25:
        raise ValueError("Video, audio and script durations disagree.")
    validate_timing(read("script.json")["lines"],read("data/words.json"),duration)
    import numpy as np
    with wave.open(str(folder/"data/narration.wav"),"rb") as wav:
        samples = np.frombuffer(wav.readframes(wav.getnframes()),dtype="<i2").astype(float)
    if not samples.size or np.std(samples)<40:
        raise ValueError("Narration is silent or missing.")
    # Inspect the actual encoded stream, independent of the source mix.
    raw = subprocess.run(["ffmpeg","-v","error","-i",str(movie),"-vn","-ac","1","-ar","16000",
                          "-f","s16le","-"],capture_output=True,check=True).stdout
    mix = np.frombuffer(raw,dtype="<i2").astype(float)
    if not mix.size or np.std(mix)<40 or np.mean(abs(mix)>=32767)>.001:
        raise ValueError("Check silent or clipped audio.")
    if not (folder/"review/all.jpg").is_file():
        raise ValueError("Missing visual review sheet.")
    return {"duration":duration,"audio_rms_db":round(20*np.log10(np.std(mix)/32768),1)}
