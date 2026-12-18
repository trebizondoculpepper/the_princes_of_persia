"""Shared portrait timeline and local export at 30 fps."""

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

FPS = 30
SIZE = "scale=1080:1920:flags=lanczos:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709"


def run(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-n", *args], check=True)


class Edit:
    def __init__(self, project, work):
        self.project = project
        self.work = work
        self.parts = []
        self.hold = (
            f"select='not(mod(n,{project.hold}))',fps={FPS}"
            if project.hold > 1
            else "null"
        )

    def picture(self, video, start, end, framing="", *, overlay=None, graph=""):
        inputs = ["-i", video]
        dest = self.work / f"part{len(self.parts)}.mp4"
        filters = (
            f"fps={FPS},trim=start_frame={start}:end_frame={end},"
            f"setpts=PTS-STARTPTS,{framing}{self.hold},tpad=stop_mode=clone:stop={self.project.hold},trim=end_frame={end - start},{SIZE}"
        )
        mode = "-vf"
        if overlay:
            inputs.extend(["-i", overlay])
            mode = "-filter_complex"
            filters = graph + filters
        run(
            *inputs,
            "-an",
            mode,
            filters,
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "16",
            dest,
        )
        self.parts.append(dest)


def assemble(project, work, output):
    edit = Edit(project, work)
    tracks = []
    for name, (start, end) in project.cuts.items():
        project.picture(edit, name, start, end)
        audio = work / f"{name}.wav"
        # Trim original float audio on frame boundaries. Limit peaks before integer conversion.
        length = (end - start) / FPS
        filters = (
            f"atrim=start_sample={start * 1600}:end_sample={end * 1600},asetpts=PTS-STARTPTS,"
            f"afade=in:d=0.018,afade=out:st={length - 0.04}:d=0.04,"
            "highpass=f=65,loudnorm=I=-18:TP=-2:LRA=9,aresample=48000,apad,"
            f"atrim=end_sample={(end - start) * 1600}"
        )
        run(
            "-i",
            project.audio(name),
            "-af",
            filters,
            "-c:a",
            "pcm_f32le",
            audio,
        )
        tracks.append(audio)

    def playlist(name, files):
        path = work / name
        path.write_text("".join(f"file '{f.name}'\n" for f in files))
        return ["-f", "concat", "-safe", "1", "-i", path]

    staged = work / "finished.mp4"
    run(
        *playlist("video.txt", edit.parts),
        *playlist("audio.txt", tracks),
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        staged,
    )
    staged.rename(output)


def export(project):
    dest = project.out / "edit"
    dest.mkdir(parents=True, exist_ok=True)
    version = 1
    while (target := dest / f"{project.root.name}_sketch_v{version:03}.mp4").exists():
        version += 1
    with TemporaryDirectory(dir=dest) as tmp:
        assemble(project, Path(tmp), target)
    print(target)


if __name__ == "__main__":
    from automation.production import legacy

    legacy("assemble")
