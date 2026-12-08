"""Asboblar ro'yxati: JOB_TOOL → run(ctx)."""
from . import ai, download, edit, lyric, shorts, subtitle, voice

TOOLS = {
    "download": download.run,
    "subtitle": subtitle.run,
    "shorts": shorts.run,
    "edit": edit.run,
    "voice": voice.run,
    "ai": ai.run,
    "lyric": lyric.run,
}
