"""fal.ai — pullik AI modellar (bitta FAL_KEY bilan hammasi).

Model nomlari shu yerda; o'zgartirish uchun repo → Settings → Secrets and variables → Actions → Variables'ga
FAL_MODEL_<KALIT> qo'shing (masalan FAL_MODEL_T2V_KLING = kling/v4/text-to-video). Kalitlar — MODELS dagi nomlar.
"""
from __future__ import annotations

import logging
import os
import time

from . import settings

log = logging.getLogger(__name__)

MODELS = {
    # matndan video
    "t2v_seedance": "bytedance/seedance-2.0/text-to-video",
    "t2v_kling": "fal-ai/kling-video/v3/pro/text-to-video",
    "t2v_veo": "fal-ai/veo3.1",
    # rasmdan video
    "i2v_seedance": "bytedance/seedance-2.0/image-to-video",
    "i2v_kling": "fal-ai/kling-video/v3/pro/image-to-video",
    "i2v_veo": "fal-ai/veo3.1/image-to-video",
    # rasm
    "t2i_nano": "fal-ai/nano-banana-2",
    "t2i_flux": "fal-ai/flux/schnell",
    # musiqa
    "music": "fal-ai/elevenlabs/music",
    # sifatni oshirish
    "up_video": "fal-ai/seedvr/upscale/video",
    "up_image": "fal-ai/seedvr/upscale/image",
}

NAMES = {"seedance": "Seedance 2.0", "kling": "Kling 3 Pro", "veo": "Veo 3.1", "nano": "Nano Banana 2",
         "flux": "FLUX schnell"}


class FalError(Exception):
    pass


def enabled() -> bool:
    return bool(os.environ.get("FAL_KEY"))


def model(key: str) -> str:
    return settings.get(f"FAL_MODEL_{key.upper()}") or MODELS[key]


def upload(path: str) -> str:
    import fal_client

    return fal_client.upload_file(path)


def run(key: str, arguments: dict, on_wait=None, timeout: int = 1800) -> dict:
    """Modelni navbat (queue) orqali ishga tushiradi va natijani qaytaradi."""
    import fal_client

    if not enabled():
        raise FalError("no-key")
    endpoint = model(key)
    log.info("fal: %s (%s)", endpoint, ", ".join(sorted(arguments)))      # prompt logga yozilmaydi
    handle = fal_client.submit(endpoint, arguments=arguments)
    t0 = time.time()
    while True:
        st = handle.status()
        name = type(st).__name__
        if name == "Completed":
            break
        if on_wait:
            pos = getattr(st, "position", None)
            on_wait(int(time.time() - t0), pos)
        if time.time() - t0 > timeout:
            raise FalError(f"{endpoint}: {timeout // 60} daqiqada tugamadi")
        time.sleep(5)
    return handle.get()


def first_url(result, prefer: tuple[str, ...] = ("video", "images", "image", "audio", "audio_file")) -> str | None:
    """Natijadan birinchi fayl havolasini topadi (modellarda javob shakli har xil)."""
    if isinstance(result, dict):
        for k in prefer:
            if k in result:
                u = first_url(result[k], prefer)
                if u:
                    return u
        if isinstance(result.get("url"), str) and result["url"].startswith("http"):
            return result["url"]
        for v in result.values():
            u = first_url(v, prefer)
            if u:
                return u
    elif isinstance(result, list):
        for v in result:
            u = first_url(v, prefer)
            if u:
                return u
    return None


def download(url: str, out: str) -> str:
    import requests

    with requests.get(url, stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(out, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    return out
