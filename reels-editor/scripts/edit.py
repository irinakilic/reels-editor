"""Local single-source Reels editor. Times in seconds."""
import argparse
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path


def probe(path):
    data = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format",
        "-of", "json", str(path)])
    return json.loads(data)


def render():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--cuts", nargs="+", type=float, required=True)
    p.add_argument("--mute", action="store_true")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--srt", type=Path)
    p.add_argument("--crop", action="store_true")
    a = p.parse_args()
    src, dst = a.source.resolve(), a.output.absolute()
    if not src.is_file() or dst.exists() or dst.suffix.lower() != ".mp4":
        p.error("Provide a local source and a new MP4 filename")
    info = probe(src)
    duration = float(info["format"]["duration"])
    sound = not a.mute and any(s["codec_type"] == "audio" for s in info["streams"])
    cuts = list(zip(a.cuts[::2], a.cuts[1::2]))
    if len(a.cuts) % 2 or any(not 0 <= x < y <= duration + .001
                              or not math.isfinite(y) for x, y in cuts):
        p.error(f"Expected start/end pairs within {duration:.3f} seconds")
    w, h = (540, 960) if a.preview else (1080, 1920)
    graph, inputs = [], ""
    for i, (x, y) in enumerate(cuts):
        graph.append(f"[0:v:0]trim={x}:{y},setpts=PTS-STARTPTS[v{i}]")
        inputs += f"[v{i}]"
        if sound:
            graph.append(f"[0:a:0]atrim={x}:{y},asetpts=PTS-STARTPTS[a{i}]")
            inputs += f"[a{i}]"
    graph.append(inputs + f"concat=n={len(cuts)}:v=1:a={int(sound)}[joined]" +
                 ("[sound]" if sound else ""))
    fit = ("increase,crop=" + f"{w}:{h}" if a.crop else
           f"decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black")
    video = f"[joined]fps=30,scale={w}:{h}:force_original_aspect_ratio={fit},setsar=1"
    with tempfile.TemporaryDirectory() as work:
        if a.srt:
            shutil.copyfile(a.srt, Path(work) / "titles.srt")
            video += ",subtitles=titles.srt:force_style='FontSize=14,Outline=1,MarginV=48'"
        graph.append(video + "[out]")
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-n", "-i", str(src),
               "-filter_complex", ";".join(graph), "-map", "[out]"]
        if sound:
            cmd += ["-map", "[sound]", "-c:a", "aac", "-b:a", "160k"]
        subprocess.run(cmd + ["-map_metadata", "-1", "-c:v", "libx264",
                       "-pix_fmt", "yuv420p", "-crf", "18", "-movflags",
                       "+faststart", str(dst)], cwd=work, check=True)
    result = probe(dst)
    streams = result["streams"]
    v = next(s for s in streams if s["codec_type"] == "video")
    seconds = float(result["format"]["duration"])
    audio = any(s["codec_type"] == "audio" for s in streams)
    print(dst.name, v["width"], v["height"], v["avg_frame_rate"], seconds, "audio", audio)
    if ((v["width"], v["height"]) != (w, h) or audio != sound
            or abs(seconds - sum(y-x for x, y in cuts)) > .12):
        raise SystemExit("Check dimensions, audio and duration before delivery")


if __name__ == "__main__":
    render()
