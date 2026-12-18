"""Render one still using production-selected references."""

import mimetypes

from google import genai
from google.genai import errors, types

from .keychain import KeychainError, lookup


def inputs(project, clip, wide=None):
    files = project.references(clip, wide)
    parts = []
    for path in files:
        mime = mimetypes.guess_type(path.name)[0]
        if mime not in ("image/jpeg", "image/png", "image/webp"):
            raise ValueError("Unsupported reference format")
        parts.extend(
            [path.stem, types.Part.from_bytes(data=path.read_bytes(), mime_type=mime)]
        )
    parts.append((project.root / "prompts" / f"{clip}.txt").read_text())
    return parts


def save(project, clip, data, mime):
    ext = {"image/jpeg": "jpeg", "image/png": "png", "image/webp": "webp"}[mime]
    folder = project.out / clip
    folder.mkdir(parents=True, exist_ok=True)
    for version in range(1, 10000):
        stem = f"{clip}_still_v{version:03d}"
        if not any(folder.glob(stem + ".*")):
            path = folder / f"{stem}.{ext}"
            with path.open("xb") as stream:
                stream.write(data)
            return path
    raise ValueError("No free version")


def render(project, clip, wide=None, submit=False):
    parts = inputs(project, clip, wide)
    print("Inputs ready:", len(parts) // 2, "references", flush=True)
    if not submit:
        return
    options = types.HttpOptions(
        retry_options=types.HttpRetryOptions(attempts=1), timeout=180000
    )
    try:
        with genai.Client(
            api_key=lookup(sync=False).decode().strip(),
            vertexai=False,
            http_options=options,
        ) as client:
            response = client.models.generate_content(
                model="gemini-3.1-flash-image",
                contents=parts,
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE"],
                    image_config=types.ImageConfig(
                        aspect_ratio="9:16", image_size="1K"
                    ),
                ),
            )
    except KeychainError as exc:
        raise SystemExit(str(exc) + "\n")
    except errors.APIError as exc:
        reason = (
            next(
                (
                    item.get("reason")
                    for item in (exc.details or {}).get("error", {}).get("details", [])
                    if isinstance(item, dict) and item.get("reason")
                ),
                None,
            )
            if isinstance(exc.details, dict)
            else None
        )
        raise SystemExit(f"Gemini status {exc.code} {exc.status} {reason}\n")
    except Exception as exc:  # noqa: BLE001 - redact provider responses
        raise SystemExit(type(exc).__name__ + "\n")
    for part in response.parts or []:
        if part.inline_data and part.inline_data.data:
            print(
                save(project, clip, part.inline_data.data, part.inline_data.mime_type)
            )
            return
    raise SystemExit("No image returned\n")


if __name__ == "__main__":
    from automation.production import legacy

    legacy("still")
