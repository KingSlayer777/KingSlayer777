"""AI voiceover (ElevenLabs) and faceless vertical video assembly (FFmpeg)."""
from __future__ import annotations

import logging
import subprocess
import sys
import textwrap
from pathlib import Path

import requests

from .brand import Brand
from .models import Product, VideoScript

log = logging.getLogger(__name__)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W, H = 1080, 1920
WORDS_PER_SECOND = 2.6


def _run(cmd: list[str]) -> None:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd[:4])}...\n{result.stderr[-2000:]}")


def duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


class Voice:
    """Voiceover backends: Piper (free, runs locally), ElevenLabs (paid), or silent placeholder."""

    def __init__(self, api_key: str, voice_id: str, dry_run: bool, piper_model: str = ""):
        self.api_key, self.voice_id, self.dry_run, self.piper_model = api_key, voice_id, dry_run, piper_model

    def speak(self, text: str, out: Path) -> Path:
        if self.piper_model:
            wav = out.with_suffix(".wav")
            text_file = out.with_suffix(".txt")
            text_file.write_text(text)
            _run([sys.executable, "-m", "piper", "-m", self.piper_model, "-i", str(text_file), "-f", str(wav)])
            return wav
        if self.dry_run:
            # Silent placeholder timed like real speech, so the whole pipeline runs offline.
            seconds = max(1.5, len(text.split()) / WORDS_PER_SECOND)
            _run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                  "-t", f"{seconds:.2f}", "-c:a", "libmp3lame", str(out)])
            return out
        r = requests.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}",
            params={"output_format": "mp3_44100_128"},
            headers={"xi-api-key": self.api_key},
            json={"text": text, "model_id": "eleven_multilingual_v2"},
            timeout=120,
        )
        r.raise_for_status()
        out.write_bytes(r.content)
        return out


def _ffcolor(hex_color: str) -> str:
    return "0x" + hex_color.lstrip("#")


def _download(url: str, dest: Path) -> Path | None:
    try:
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        dest.write_bytes(r.content)
        return dest
    except requests.RequestException as exc:
        log.warning("Could not download product image %s: %s", url, exc)
        return None


def render_video(script: VideoScript, product: Product, brand: Brand, voice: Voice, workdir: Path) -> Path:
    """Build a 1080x1920 MP4: one segment per scene (image or text card + caption + voice)."""
    workdir.mkdir(parents=True, exist_ok=True)
    images = [p for i, u in enumerate(product.image_urls)
              if (p := _download(u, workdir / f"img{i}.jpg"))]
    bg, fg = _ffcolor(brand.brand_color), _ffcolor(brand.text_color)
    segments: list[Path] = []

    for i, scene in enumerate(script.scenes):
        audio = voice.speak(scene.voiceover, workdir / f"vo{i}.mp3")
        seconds = duration(audio) + 0.3
        text_file = workdir / f"text{i}.txt"
        text_file.write_text("\n".join(textwrap.wrap(scene.on_screen_text, 16)) or " ")
        use_image = scene.visual == "product" and images
        if use_image:
            source = ["-loop", "1", "-i", str(images[i % len(images)])]
            frame = (f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
                     f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={bg},")
            text_y = "h*0.12"
        else:
            source = ["-f", "lavfi", "-i", f"color=c={bg}:s={W}x{H}"]
            frame = ""
            text_y = "(h-text_h)/2"
        draw = (f"drawtext=fontfile={FONT}:textfile={text_file}:fontsize=84:fontcolor={fg}:"
                f"line_spacing=18:box=1:boxcolor=black@0.45:boxborderw=30:"
                f"x=(w-text_w)/2:y={text_y}")
        seg = workdir / f"seg{i}.mp4"
        _run(["ffmpeg", "-y", *source, "-i", str(audio), "-t", f"{seconds:.2f}",
              "-vf", f"{frame}{draw},format=yuv420p", "-r", "30",
              "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", "-ar", "44100", "-ac", "1",
              "-af", "apad", "-shortest", str(seg)])
        segments.append(seg)

    listing = workdir / "segments.txt"
    listing.write_text("".join(f"file '{s.name}'\n" for s in segments))
    final = workdir / "final.mp4"
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
          "-movflags", "+faststart", str(final)])
    return final
