"""Session-only profiles. No application titles or playback metadata are saved."""

from .direct import SCANS, direct_plan
from .model import SIDE_KEYS, PRESETS, chord, check
from threading import Event, Thread
import time

DEFAULT_GAMES = frozenset(
    "cs2.exe dota2.exe gta5.exe gta5_enhanced.exe rocketleague.exe rocketleague_x64.exe valorant-win64-shipping.exe fortniteclient-win64-shipping.exe r5apex.exe leagueoflegends.exe".split()
) | {
    "league of legends.exe",
    "tslgame.exe",
    "minecraft.windows.exe",
    "robloxplayerbeta.exe",
    "eldenring.exe",
    "cyberpunk2077.exe",
    "overwatch.exe",
    "rainbowsix.exe",
    "cod.exe",
    "forzahorizon5.exe",
    "witcher3.exe",
    "rdr2.exe",
}

DOCUMENTS = {
    "winword",
    "notepad",
    "notepad++",
    "word",
    "wpswriter",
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


def category(exe, title, playing, games=DEFAULT_GAMES):
    if exe.casefold() in games:
        return "Gaming"
    name = exe.casefold().removesuffix(".exe")
    if name in DOCUMENTS:
        return "Documents"
    title = title.casefold()
    if name in BROWSERS and any(
        s in title
        for s in (
            "google docs",
            "docs.google.com",
            " - word",
            " - excel",
            " - powerpoint",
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


def wheel_plan(config, name):
    """Keep usable single actions even when a profile needs the full engine."""
    profile = config["profiles"][name]
    try:
        return direct_plan(dict(config, active=name), allow_empty=True), False
    except ValueError:
        result = {}
        for button in SIDE_KEYS:
            single = profile.get(button, {}).get("Single")
            if single:
                isolated = {name: {button: {"Single": single}}}
                try:
                    result.update(direct_plan(dict(config, active=name, profiles=isolated)))
                except ValueError:
                    continue
        return result, True


def plans(config, base, *, wheel=False):
    check(
        all(set(chord(PRESETS["Paste"])) != set(chord(h)) for h in config["hotkeys"]),
        "Change the app shortcut that conflicts with Paste first.",
    )
    result = {
        "Base": base,
        "Gaming": (
            wheel_plan(config, "Gaming")[0]
            if wheel
            else direct_plan(dict(config, active="Gaming"), allow_empty=True)
        ),
    }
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
        self.loop = None
        self.until = 0
        Thread(target=self.run, daemon=True).start()

    def request_skip(self, forward, callback):
        if not self.loop or self.unavailable or self.stop.is_set():
            return False

        async def run():
            import asyncio

            if self.stop.is_set():
                return
            try:
                result = await asyncio.wait_for(skip_session(self.manager, forward), 1.5)
            except asyncio.TimeoutError:
                result = None
            except Exception:
                result = False
            if not self.stop.is_set():
                callback(result)

        try:
            loop = self.loop
            loop.call_soon_threadsafe(lambda: loop.create_task(run()))
            return True
        except (RuntimeError, AttributeError):
            return False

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
        self.manager = manager
        self.loop = asyncio.get_running_loop()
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


def track_shortcut(exe, title, forward):
    name = exe.casefold().removesuffix(".exe")
    title = title.casefold()
    if name in BROWSERS and (
        " - youtube" in title or title.startswith(("youtube - ", "youtube music"))
    ):
        return "Shift+N" if forward else "Shift+P"
    return {
        "spotify": ("Ctrl+Right", "Ctrl+Left"),
        "vlc": ("N", "P"),
        "wmplayer": ("Ctrl+F", "Ctrl+B"),
    }.get(name, (None, None))[0 if forward else 1]


async def skip_session(manager, forward):
    """Return False only when a fallback command is safe to send."""
    session = manager.get_current_session()
    if not session:
        return False
    controls = session.get_playback_info().controls
    if forward:
        if not controls.is_next_enabled:
            return False
        return await session.try_skip_next_async()
    if not controls.is_previous_enabled:
        return False
    return await session.try_skip_previous_async()


class ProfileCycle:
    """Use a temporary selection in recognized windows and a fallback elsewhere."""

    def __init__(self, config, routes):
        self.names = {"Media": "Media", "Documents": "Documents", "Gaming": "Gaming"}
        self.base = "Base"
        self.override = None
        self.limited = set()
        for name in config["profiles"]:
            key = "Base" if name == config["active"] else "profile/" + name
            if name == "Gaming":
                key = "Gaming"
                if name == config["active"]:
                    self.base = key
            routes[key], limited = wheel_plan(config, name)
            if limited:
                self.limited.add(key)
            self.names[key] = name if name not in ("Media", "Documents") else name + " (saved)"

    def resolve(self, group, hwnd):
        if not group:
            return None
        if self.override and self.override[:2] == (group, hwnd):
            return self.override[2]
        return self.base if group == "Base" else group

    def update(self, group, hwnd, step=0):
        if self.override and self.override[:2] != (group, hwnd):
            self.override = None
        current = self.resolve(group, hwnd)
        if not current or not step:
            return current
        keys = list(self.names)
        target = keys[(keys.index(current) + step) % len(keys)]
        if group == "Base":
            self.base = target
        else:
            self.override = (group, hwnd, target)
        return target
