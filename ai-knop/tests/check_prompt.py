"""Feed synthetic frames from the Termux script to Codex's offline prompt renderer."""
import base64
import json
import os
from pathlib import Path
import runpy
import subprocess as sp
import sys
import tempfile
from unittest.mock import patch

script = Path(__file__).resolve().parents[2] / "bin" / "termux-file-editor"
original_run = sp.run

def inspect_image(part):
    url = part["image_url"]
    assert url.startswith("data:image/") and ";base64," in url
    raw = base64.b64decode(url.split(",", 1)[1], validate=True)
    return sp.check_output([
        "ffmpeg", "-v", "error", "-i", "pipe:0", "-frames:v", "1",
        "-vf", "scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
    ], input=raw)

def check(path, key):
    requests = []
    def offline(argv, *args, **kwargs):
        if argv[0] != "codex":
            return original_run(argv, *args, **kwargs)
        flags = argv[1:]
        if key == "4":
            assert flags[:2] == ["resume", "--last"]
            flags = flags[2:]
        assert flags[0] == "-i" and flags[-2] == "--"
        proc = original_run(["codex", "debug", "prompt-input", *flags],
                            check=True, capture_output=True, timeout=20)
        payload = json.loads(proc.stdout)
        last = payload[-1]
        assert last["role"] == "user"
        content = last["content"]
        assert content[-1]["text"] == flags[-1]
        assert "eerstvolgende stap" in flags[-1]
        images = [p for p in content if p["type"] == "input_image"]
        requests.append(len(images))
        if key == "3":
            assert len(images) == 1
            r, g, b = inspect_image(images[0])
            assert b > 200 and r < 40 and g < 40
        else:
            assert len(images) == 8
            assert max(inspect_image(images[0])) < 20
            assert min(inspect_image(images[-1])) > 230
            assert "9.85" in flags[-1]
        return proc
    with patch.object(sys, "argv", [str(script), str(path)]), patch("builtins.input", return_value=key), patch.object(sp, "run", offline):
        runpy.run_path(str(script), run_name="__main__")
    assert len(requests) == 1
    print(f"Codex offline • keuze {key} • {requests[0]} beeld(en) en instructie correct")

if __name__ == "__main__":
    start = os.getcwd()
    safe = {k: os.environ[k] for k in ("PATH","TMPDIR","PREFIX","ANDROID_ROOT","ANDROID_DATA","LD_PRELOAD") if k in os.environ}
    with tempfile.TemporaryDirectory() as h, patch.dict(os.environ, safe, clear=True):
        folder = Path(h) / "downloads"
        folder.mkdir()
        (Path(h) / ".codex").mkdir()
        os.environ.update(HOME=h, CODEX_HOME=str(Path(h) / ".codex"))
        photo = folder / "test.png"
        movie = folder / "test.mp4"
        ff = ["ffmpeg","-v","error","-f","lavfi","-i"]
        sp.run(ff + ["color=blue:s=360x780","-frames:v","1",str(photo)],check=True)
        sp.run(ff + ["color=black:s=128x128:r=10:d=10","-vf",
                     "drawbox=color=white:t=fill:enable='gte(t,9.5)'","-c:v","libx264",str(movie)],check=True)
        try:
            check(photo, "3")
            check(movie, "4")
        finally:
            os.chdir(start)
