"""Vokal va musiqani ajratish: Demucs (htdemucs), CPU'da.

torchaudio.save ishlatilmaydi (yangi versiyalarda torchcodec talab qiladi) — audio ffmpeg orqali o'qiladi/yoziladi.
"""
from __future__ import annotations

import logging
import subprocess

import numpy as np

log = logging.getLogger(__name__)
_model = None


def _load_stereo(path: str, sr: int) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-vn", "-ac", "2", "-ar", str(sr),
                          "-f", "f32le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).T.copy()      # (2, N)


def _save(arr: np.ndarray, sr: int, out: str):
    data = np.ascontiguousarray(np.clip(arr, -1, 1).T.astype(np.float32)).tobytes()
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", "-",
                    out], input=data, check=True)


def split(path: str, vocals_out: str, music_out: str, progress=None) -> tuple[str, str]:
    """(vokal, musiqa) fayllarini yozadi. progress(foiz) — ixtiyoriy."""
    global _model
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model

    torch.set_num_threads(max(1, torch.get_num_threads()))
    if _model is None:
        _model = get_model("htdemucs")
        _model.eval()
    sr = _model.samplerate
    wav = torch.from_numpy(_load_stereo(path, sr))
    ref = wav.mean(0)
    mean, std = ref.mean(), ref.std() + 1e-8
    x = ((wav - mean) / std)[None]
    with torch.no_grad():
        out = apply_model(_model, x, device="cpu", split=True, overlap=0.2, progress=False, num_workers=0)[0]
    out = out * std + mean
    names = list(_model.sources)
    vi = names.index("vocals")
    vocals = out[vi].numpy()
    music = sum(out[i] for i in range(len(names)) if i != vi).numpy()
    _save(vocals, sr, vocals_out)
    _save(music, sr, music_out)
    log.info("Demucs: %s → vokal + musiqa", path)
    return vocals_out, music_out
