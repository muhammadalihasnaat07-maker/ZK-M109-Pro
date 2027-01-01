"""Session-only profiles. No application titles or playback metadata are saved."""

from .direct import SCANS
from .model import SIDE_KEYS, PRESETS, chord, check
from threading import Event, Thread
import time

DOCUMENTS = {
    "winword",
    "excel",
    "powerpnt",
    "onenote",
    "onenoteim",
    "soffice.bin",
    "swriter",
    "scalc",
    "wps",
    "et",
    "wordpad",
    "onlyoffice",
    "desktopeditors",
}
MEDIA = {
    "vlc",
    "spotify",
    "wmplayer",
    "microsoft.media.player",
    "music.ui",
    "video.ui",
    "mediaplayer",
    "potplayermini64",
    "potplayermini",
    "mpv",
    "mpc-hc64",
    "mpc-hc",
    "mpc-be64",
    "mpc-be",
    "itunes",
    "applemusic",
    "netflix",
    "foobar2000",
    "aimp",
    "winamp",
    "kmplayer",
}
BROWSERS = {"chrome", "msedge", "firefox", "brave", "opera", "vivaldi", "arc"}
RULES = {
    "Documents": ("Copy", "Redo", "Undo"),
    "Media": ("Play/pause", "Volume up", "Volume down"),
}


def category(exe, title, playing):
    name = exe.casefold().removesuffix(".exe")
    if name in DOCUMENTS:
        return "Documents"
    title = title.casefold()
    if name in BROWSERS and any(
        s in title
        for s in (
            "google docs",
            "google sheets",
            "google slides",
            "word for the web",
            "excel for the web",
            " - word online",
            " - excel online",
        )
    ):
        return "Documents"
    if name in MEDIA or playing:
        return "Media"
    if name in BROWSERS and any(
        s in title
        for s in (
            "youtube - ",
            " - youtube",
            "youtube music",
            "spotify –",
            "spotify -",
            "netflix",
            "prime video",
            " - twitch",
            "soundcloud",
            " - vimeo",
        )
    ):
        return "Media"
    if name == "applicationframehost" and title in {"media player", "movies & tv", "groove music"}:
        return "Media"
    return "Base"


def plans(config, base):
    check(
        all(set(chord(PRESETS["Paste"])) != set(chord(h)) for h in config["hotkeys"]),
        "Change the app shortcut that conflicts with Paste first.",
    )
    result = {"Base": base}
    for name, actions in RULES.items():
        result[name] = {}
        for scan, b, action in zip(SCANS, SIDE_KEYS, actions):
            check(
                all(set(chord(PRESETS[action])) != set(chord(h)) for h in config["hotkeys"]),
                f"Change the app shortcut that conflicts with {action} first.",
            )
            result[name][scan] = (b, action, "")
    return result


class Playback:
    def __init__(self):
        self.stop = Event()
        self.unavailable = False
        self.until = 0
        Thread(target=self.run, daemon=True).start()

    def playing(self):
        return not self.unavailable and time.monotonic() < self.until

    def run(self):
        import ctypes, asyncio

        api = ctypes.windll.combase
        initialized = api.RoInitialize(1) >= 0
        try:
            if not initialized:
                raise OSError()
            asyncio.run(self.watch())
        except Exception:
            self.unavailable = True
        finally:
            if initialized:
                api.RoUninitialize()

    async def watch(self):
        import asyncio
        import winrt.windows.foundation.collections
        import winrt.windows.media
        import winrt.windows.storage.streams
        from winrt.windows.media.control import (
            GlobalSystemMediaTransportControlsSessionManager as Manager,
            GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status,
        )

        manager = await asyncio.wait_for(Manager.request_async(), 5)
        while not self.stop.is_set():
            active = False
            for session in manager.get_sessions():
                try:
                    if session.get_playback_info().playback_status == Status.PLAYING:
                        active = True
                        break
                except OSError:
                    continue
            if active:
                self.until = time.monotonic() + 6
            await asyncio.sleep(0.6)
