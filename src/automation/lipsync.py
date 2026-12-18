"""Submit and resume the selected performance. Store only job and asset IDs."""

import itertools
import subprocess
import time

import requests

from image_generation.keychain import lookup

base = "https://api.sync.so/v2"


def sync(project, clip):
    folder = project.out / clip
    take = project.takes[clip]
    motion, version = take["motion"], take["sync"]
    job = folder / f"test_{version}.job"
    output = project.video(clip)
    if output.exists():
        print(output)
        return
    if not job.exists():
        marks = take["marks"]
        if (
            len(marks) < 2
            or list(marks[0]) != [0, 0]
            or any(a >= c or b >= d for (a, b), (c, d) in itertools.pairwise(marks))
        ):
            raise ValueError("Both timing columns must increase from zero")
        x, y, right, bottom = take["face"]
        if not (0 <= x < right <= 720 and 0 <= y < bottom <= 1280):
            raise ValueError("Face must fit the 720 x 1280 guide")
    key = lookup(sync=False, account="Sync Labs").decode().strip()

    def api(route, payload=None):
        response = requests.request(
            "POST" if payload else "GET",
            base + route,
            headers={"x-api-key": key},
            json=payload,
            timeout=60,
            allow_redirects=False,
        )
        if not response.ok:
            raise SystemExit(f"Sync {route.split('/')[1]} HTTP {response.status_code}")
        return response.json()

    def asset(file, kind, mime):
        cache = file.with_suffix(".asset")
        if not cache.exists():
            info = api(
                "/assets/upload",
                {
                    "fileName": file.name,
                    "contentType": mime,
                    "size": file.stat().st_size,
                },
            )
            with file.open("rb") as stream:
                response = requests.put(
                    info["uploadUrl"],
                    data=stream,
                    timeout=90,
                    headers={"Content-Type": mime},
                    allow_redirects=False,
                )
            response.raise_for_status()
            registered = api(
                "/assets", {"url": info["url"], "type": kind.upper(), "name": file.name}
            )
            cache.write_text(registered["id"])
        return {"type": kind, "assetId": cache.read_text()}

    if not job.exists():
        video = folder / f"gesture_input_{motion}.mp4"
        audio = folder / "voice_input_v001.wav"
        # Match the guide voice's phrase boundaries to the recorded performance.
        marks = take["marks"]
        duration = str(marks[-1][1])
        expr = duration
        for (a, b), (c, d) in reversed(list(itertools.pairwise(marks))):
            expr = f"if(lt(T,{c}),{b}+(T-{a})*{(d - b) / (c - a)},{expr})"
        timing = f"settb=AVTB,setpts='({expr})/TB',fps=30,tpad=stop_mode=clone:stop_duration=1"
        for target, source, opts in [
            (
                video,
                folder / f"{clip}_motion_{motion}.mp4",
                [
                    "-an",
                    "-vf",
                    timing,
                    "-t",
                    duration,
                    "-r",
                    "30",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:v",
                    "libx264",
                    "-crf",
                    "16",
                ],
            ),
            (
                audio,
                project.audio(clip),
                ["-t", duration, "-c:a", "pcm_s16le"],
            ),
        ]:
            if not target.exists():
                subprocess.run(
                    ["ffmpeg", "-v", "error", "-n", "-i", source, *opts, target],
                    check=True,
                )
        inputs = [
            asset(video, "video", "video/mp4"),
            asset(audio, "audio", "audio/wav"),
        ]
        # Fixed camera, with a small head turn. Include the ears and chin.
        geometry = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-count_frames",
                "-show_entries",
                "stream=width,height,nb_read_frames",
                "-of",
                "csv=p=0",
                video,
            ],
            text=True,
        )
        width, height, frames = map(int, geometry.strip().split(","))
        if (width, height) != (720, 1280):
            raise SystemExit("Recheck the face box for this resolution")
        selection = {"auto_detect": False, "bounding_boxes": [take["face"]] * frames}
        payload = {
            "model": "sync-3",
            "input": inputs,
            "options": {"active_speaker_detection": selection},
        }
        job.write_text(api("/generate", payload)["id"])
    while True:
        result = api("/generate/" + job.read_text())
        status = result["status"]
        print(status, flush=True)
        if status == "COMPLETED":
            download = requests.get(result["outputUrl"], timeout=120)
            download.raise_for_status()
            with output.open("xb") as stream:
                stream.write(download.content)
            break
        if status not in {"PENDING", "PROCESSING", "QUEUED", "RUNNING"}:
            raise SystemExit(1)
        time.sleep(10)


if __name__ == "__main__":
    from automation.production import legacy

    legacy("sync")
