"""python -m pytest tests/ — asboblarni haqiqiy ffmpeg bilan sinash (Telegram va tarmoq soxta).

Whisper/Demucs/fal kerak bo'lmagan amallar to'liq ishlatiladi; natija fayllari tekshiriladi.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio import job, media  # noqa: E402
from studio.tools import TOOLS, lyric, shorts  # noqa: E402

FIX = tempfile.mkdtemp(prefix="fix_")


def _mk(name, *args):
    path = os.path.join(FIX, name)
    if not os.path.exists(path):
        subprocess.run(["ffmpeg", "-v", "error", "-y", *args, path], check=True)
    return path


@pytest.fixture(scope="session")
def fx():
    return {
        "h": _mk("h.mp4", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=8", "-f", "lavfi", "-i",
                 "sine=f=440:d=8", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest"),
        "v": _mk("v.mp4", "-f", "lavfi", "-i", "testsrc=s=720x1280:r=25:d=5", "-c:v", "libx264", "-pix_fmt",
                 "yuv420p"),
        "a": _mk("a.mp3", "-f", "lavfi", "-i", "sine=f=330:d=12", "-c:a", "libmp3lame"),
        "logo": _mk("logo.png", "-f", "lavfi", "-i", "color=red@0.8:s=300x120,format=rgba", "-frames:v", "1"),
    }


class FakeTG:
    def __init__(self):
        self.sent = []
        self.statuses = []

    def status(self, text, force=False):
        self.statuses.append(text)

    def send_text(self, text, buttons=None):
        self.sent.append(("text", text, buttons))
        return {"ok": True}

    def _f(self, kind, path, *a, **k):
        assert os.path.getsize(path) > 0
        self.sent.append((kind, path, media.probe(path) if kind in ("video", "audio") else None))
        return True

    def send_video(self, path, caption="", *a, **k):
        return self._f("video", path)

    def send_audio(self, path, caption="", *a, **k):
        return self._f("audio", path)

    def send_photo(self, path, caption=""):
        return self._f("photo", path)

    def send_document(self, path, caption=""):
        return self._f("document", path)

    def send_animation(self, path, caption=""):
        return self._f("animation", path)

    def send_album(self, photos):
        self.sent.append(("album", photos, None))
        return True


def make_ctx(monkeypatch, tool, op, inputs, params):
    files = {}

    def fake_dl(token, file_id, out_dir, name, tries=3):
        src = files[file_id]
        dst = os.path.join(out_dir, name + os.path.splitext(src)[1])
        shutil.copy(src, dst)
        return dst

    monkeypatch.setattr(media, "download_telegram", fake_dl)
    inp = {}
    for k, paths in inputs.items():
        inp[k] = []
        for i, p in enumerate(paths):
            fid = f"FILEID_{k}_{i}_xxxxxxxx"
            files[fid] = p
            typ = "photo" if p.endswith(".png") else "audio" if p.endswith(".mp3") else "video"
            inp[k].append({"kind": "tg", "src": fid, "type": typ})
    env = {"TG_BOT_TOKEN": "123:abc", "JOB_TOOL": tool, "JOB_OP": op, "JOB_KEY": "7-testtest",
           "JOB_INPUTS": json.dumps(inp), "JOB_PARAMS": json.dumps(params), "JOB_CHAT": "1"}
    ctx = job.Ctx(env)
    ctx.tg = FakeTG()
    return ctx


def run(ctx):
    TOOLS[ctx.tool](ctx)
    return ctx.tg.sent


@pytest.mark.parametrize("op,inputs,params,check", [
    ("trim", {"src": ["h"]}, {"range": "1-4"}, lambda s: abs(s[0][2]["duration"] - 3) < 0.3),
    ("trim", {"src": ["a"]}, {"range": "0:02-0:05"}, lambda s: s[0][0] == "audio"),
    ("merge", {"src": ["h", "v"]}, {"transition": "none"}, lambda s: abs(s[0][2]["duration"] - 13) < 0.5),
    ("merge", {"src": ["h", "v", "h"]}, {"transition": "fade"}, lambda s: abs(s[0][2]["duration"] - 20) < 0.6),
    ("aspect", {"src": ["h"]}, {"ratio": "9:16", "fit": "blur"},
     lambda s: (s[0][2]["width"], s[0][2]["height"]) == (1080, 1920)),
    ("aspect", {"src": ["h"]}, {"ratio": "1:1", "fit": "crop"},
     lambda s: (s[0][2]["width"], s[0][2]["height"]) == (1080, 1080)),
    ("speed", {"src": ["h"]}, {"factor": "2"}, lambda s: abs(s[0][2]["duration"] - 4) < 0.3),
    ("speed", {"src": ["h"]}, {"factor": "3"}, lambda s: abs(s[0][2]["duration"] - 2.67) < 0.3),
    ("music", {"src": ["h"], "music": ["a"]}, {"mode": "mix", "vol": "0.3"}, lambda s: s[0][2]["has_audio"]),
    ("music", {"src": ["v"], "music": ["a"]}, {"mode": "mix"}, lambda s: s[0][2]["has_audio"]),
    ("mute", {"src": ["h"]}, {}, lambda s: not s[0][2]["has_audio"]),
    ("audio", {"src": ["h"]}, {}, lambda s: s[0][0] == "audio"),
    ("compress", {"src": ["h"]}, {"size": "480"}, lambda s: min(s[0][2]["width"], s[0][2]["height"]) == 480),
    ("logo", {"src": ["h"], "logo": ["logo"]}, {"corner": "br"}, lambda s: s[0][0] == "video"),
    ("text", {"src": ["v"]}, {"text": "Salom do‘stlar! Bugun juda qiziq video", "place": "top"},
     lambda s: s[0][0] == "video"),
    ("gif", {"src": ["h"]}, {}, lambda s: s[0][0] == "animation"),
    ("reverse", {"src": ["h"]}, {}, lambda s: abs(s[0][2]["duration"] - 8) < 0.3),
])
def test_edit_ops(monkeypatch, fx, op, inputs, params, check):
    ctx = make_ctx(monkeypatch, "edit", op, {k: [fx[x] for x in v] for k, v in inputs.items()}, params)
    sent = run(ctx)
    assert sent, f"{op}: hech narsa yuborilmadi"
    assert check(sent), f"{op}: {sent}"


def test_edit_bad_range_is_user_error(monkeypatch, fx):
    ctx = make_ctx(monkeypatch, "edit", "trim", {"src": [fx["h"]]}, {"range": "abc"})
    with pytest.raises(job.UserError):
        run(ctx)


def test_shorts_manual_crop_no_speech(monkeypatch, fx):
    """Nutq yo'q video: chegaralar o'zgarmaydi, 9:16 klip chiqadi (Whisper soxtalashtirilgan)."""
    ctx = make_ctx(monkeypatch, "shorts", "", {"src": [fx["h"]]},
                   {"mode": "manual", "ranges": "0:01-0:04, 5-7", "fit": "crop", "subs": "1"})
    monkeypatch.setattr(job.Ctx, "words", lambda self, *a, **k: ([
        {"start": 1.2, "end": 1.5, "text": "Salom", "seg_end": False},
        {"start": 1.6, "end": 2.0, "text": "dunyo.", "seg_end": True}], "uz"))
    sent = run(ctx)
    vids = [s for s in sent if s[0] == "video"]
    assert len(vids) == 2
    assert (vids[0][2]["width"], vids[0][2]["height"]) == (1080, 1920)


def test_snap_moves_to_sentence_edges():
    sents = [{"start": 10.0, "end": 14.0}, {"start": 14.5, "end": 21.0}, {"start": 21.4, "end": 30.0}]
    a, b = shorts.snap(12.0, 25.0, sents, 100)
    assert a == pytest.approx(9.85) and b == pytest.approx(30.35)


def test_split_full_respects_sentences():
    sents = [{"start": i * 10.0, "end": i * 10.0 + 9.0, "text": "x"} for i in range(12)]
    parts = shorts.split_full(sents, 120.0, 30)
    assert all(15 <= b - a <= 45 for a, b in parts[:-1])
    assert parts[0][0] == 0 and parts[-1][1] == 120.0


def test_heatmap_picks_peak():
    hm = [{"start_time": t, "end_time": t + 5, "value": 1.0 if 60 <= t < 100 else 0.1} for t in range(0, 300, 5)]
    w = shorts.from_heatmap(hm, 300, 1)
    assert 50 <= w[0][0] <= 70


def test_lyric_align_fixes_misheard_words():
    words = []
    t = 1.0
    for w in "kor yogadi ok opok shahar uhlar jim sening ovozing kalbimda".split():
        words.append({"start": t, "end": t + 0.3, "text": w})
        t += 0.5
    lines = lyric.align(lyric.parse_lyrics("Qor yog‘adi oq-oppoq,\nshahar uxlar jim\n\n[Chorus]\nSening ovozing "
                                           "qalbimda\nBu qator qo‘shiqda yo‘q umuman boshqa joyda"), words)
    assert [w["text"] for w in lines[0]] == ["Qor", "yog‘adi", "oq-oppoq,"]
    assert lines[1][0]["start"] == pytest.approx(3.0, abs=0.4)
    starts = [w["start"] for ln in lines for w in ln]
    assert starts == sorted(starts)
    assert len(lines) == 3      # topilmagan oxirgi qator tashlanadi


def test_lyric_render_short(monkeypatch, fx):
    from studio import kaset
    out = os.path.join(FIX, "k.mp4")
    lines = [[{"start": 0.5, "end": 0.9, "text": "Salom"}, {"start": 1.0, "end": 1.6, "text": "qish"}]]
    kaset.render(fx["a"], lines, out, title="Test", artist="Men", season="winter", aspect="9:16", duration=3)
    info = media.probe(out)
    assert (info["width"], info["height"]) == (1080, 1920) and info["has_audio"]


def test_needs_groups():
    from studio.needs import groups
    assert groups("voice", "dub") == ["whisper", "demucs", "tts", "translate"]
    assert groups("edit", "trim") == []
    assert groups("lyric", "") == ["whisper", "demucs"]


def test_payload_from_event_file(tmp_path):
    from studio import payload
    ev = tmp_path / "event.json"
    ev.write_text(json.dumps({"client_payload": {
        "tool": "voice", "op": "dub", "key": "5-abcdefgh", "inputs": json.dumps({"src": []}),
        "params": json.dumps({"to": "uz"}), "chat_id": 42, "status_id": 7, "reply_to": 3}}))
    p = payload.load({"GITHUB_EVENT_PATH": str(ev)})
    assert p["JOB_TOOL"] == "voice" and p["JOB_CHAT"] == "42" and json.loads(p["JOB_PARAMS"]) == {"to": "uz"}
    out = subprocess.run([sys.executable, "-m", "studio.needs"], capture_output=True, text=True, check=True,
                         cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         env={**os.environ, "GITHUB_EVENT_PATH": str(ev)}).stdout.split()
    assert out == ["whisper", "demucs", "tts", "translate"]
