import json
import os
from pathlib import Path

BLAZE_ROOT = Path(os.environ["APPDATA"]) / "BlazeImageSystem"
CONFIG_FILE = BLAZE_ROOT / "config" / "blaze_config.json"


DEFAULT_CONFIG = {
    "comfyui_path": "C:\\BlazeImageSystem\\ComfyUI",
    "comfyui_api_url": "http://127.0.0.1:8188",
    "default_sampler": "euler",
    "default_steps": 20,
    "default_width": 1024,
    "default_height": 1024,
    "default_cfg": 7.0,
    "default_checkpoint": "",
}


def load_config():
    if not CONFIG_FILE.exists():
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(json.dumps(DEFAULT_CONFIG, indent=2), encoding="utf-8")
        return dict(DEFAULT_CONFIG)

    raw = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    config = dict(DEFAULT_CONFIG)
    config.update(raw)
    return config
