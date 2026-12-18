"""Generate a speaking guide for one selected shot."""

import base64
import subprocess

from google import genai
from google.genai import types

from .keychain import lookup


def generate(project, clip, stage="motion"):
    take, source, crop = project.guide(clip, stage)
    motion = take["motion"]
    root = project.out / clip
    root.mkdir(parents=True, exist_ok=True)
    target = root / f"{clip}_{stage}_{motion}.mp4"
    if target.exists():
        raise SystemExit("Motion already exists")
    frame = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            source,
            "-vf",
            f"{crop},scale=720:1280",
            "-f",
            "image2pipe",
            "-c:v",
            "mjpeg",
            "-q:v",
            "2",
            "-",
        ]
    )
    prompt = (project.root / "prompts" / f"{clip}_{stage}_{motion}.txt").read_text()
    with genai.Client(
        api_key=lookup(sync=False).decode().strip(),
        vertexai=False,
        http_options=types.HttpOptions(
            timeout=360000, retry_options=types.HttpRetryOptions(attempts=1)
        ),
    ) as client:
        result = client.interactions.create(
            model="gemini-omni-flash-preview",
            input=[
                {
                    "type": "image",
                    "data": base64.b64encode(frame).decode(),
                    "mime_type": "image/jpeg",
                },
                {"type": "text", "text": prompt},
            ],
            response_format={
                "type": "video",
                "aspect_ratio": "9:16",
                "duration": str(take["duration"]) + "s",
            },
        )
        data = base64.b64decode(result.output_video.data)
    with target.open("xb") as f:
        f.write(data)


def reactions():
    from automation.production import legacy

    legacy("reactions")


if __name__ == "__main__":
    from automation.production import legacy

    legacy("motion")
