import uuid
from typing import Any, Dict

import requests


class ComfyClientError(Exception):
    pass


def api_base_url(config: Dict[str, Any]) -> str:
    return config.get("comfyui_api_url", "http://127.0.0.1:8188").rstrip("/")


def check_connection(config: Dict[str, Any]) -> Dict[str, Any]:
    base_url = api_base_url(config)
    response = requests.get(f"{base_url}/system_stats", timeout=5)
    response.raise_for_status()
    return response.json()


def _build_prompt_graph(job: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    ckpt_name = config.get("default_checkpoint", "").strip()
    if not ckpt_name:
        raise ComfyClientError(
            "Config is missing 'default_checkpoint'. Add it to blaze_config.json, "
            "for example: \"default_checkpoint\": \"sd_xl_base_1.0.safetensors\""
        )

    steps = int(config.get("default_steps", 20))
    sampler = config.get("default_sampler", "euler")
    width = int(config.get("default_width", 1024))
    height = int(config.get("default_height", 1024))
    cfg = float(config.get("default_cfg", 7.0))

    return {
        "3": {
            "class_type": "KSampler",
            "inputs": {
                "seed": 0,
                "steps": steps,
                "cfg": cfg,
                "sampler_name": sampler,
                "scheduler": "normal",
                "denoise": 1,
                "model": ["4", 0],
                "positive": ["6", 0],
                "negative": ["7", 0],
                "latent_image": ["5", 0],
            },
        },
        "4": {
            "class_type": "CheckpointLoaderSimple",
            "inputs": {
                "ckpt_name": ckpt_name,
            },
        },
        "5": {
            "class_type": "EmptyLatentImage",
            "inputs": {
                "width": width,
                "height": height,
                "batch_size": 1,
            },
        },
        "6": {
            "class_type": "CLIPTextEncode",
            "inputs": {
                "text": job.get("prompt", ""),
                "clip": ["4", 1],
            },
        },
        "7": {
            "class_type": "CLIPTextEncode",
            "inputs": {
                "text": job.get("negative", ""),
                "clip": ["4", 1],
            },
        },
        "8": {
            "class_type": "VAEDecode",
            "inputs": {
                "samples": ["3", 0],
                "vae": ["4", 2],
            },
        },
        "9": {
            "class_type": "SaveImage",
            "inputs": {
                "filename_prefix": "Blaze",
                "images": ["8", 0],
            },
        },
    }


def submit_job(job: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    base_url = api_base_url(config)
    graph = _build_prompt_graph(job, config)

    payload = {
        "prompt": graph,
        "client_id": str(uuid.uuid4()),
    }

    response = requests.post(f"{base_url}/prompt", json=payload, timeout=15)
    response.raise_for_status()
    data = response.json()

    if "prompt_id" not in data:
        raise ComfyClientError("ComfyUI response did not include prompt_id.")

    return data


def get_history(prompt_id: str, config: Dict[str, Any]) -> Dict[str, Any]:
    base_url = api_base_url(config)
    response = requests.get(f"{base_url}/history/{prompt_id}", timeout=10)
    response.raise_for_status()
    return response.json()


def extract_output_files(history_payload: Dict[str, Any], prompt_id: str) -> list[str]:
    prompt_entry = history_payload.get(prompt_id)
    if not prompt_entry:
        return []

    outputs = prompt_entry.get("outputs", {})
    files: list[str] = []
    for node_data in outputs.values():
        images = node_data.get("images", [])
        for image in images:
            filename = image.get("filename")
            subfolder = image.get("subfolder", "")
            if filename:
                files.append(f"{subfolder}/{filename}" if subfolder else filename)
    return files
