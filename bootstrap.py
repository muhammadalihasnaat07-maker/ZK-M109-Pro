"""Windows setup helpers. Probing must work even on an older Python 3."""

from pathlib import Path
import platform
import struct
import subprocess
import sys
import sysconfig

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv"


def compatible(version, bits, implementation, free_threaded):
    return (
        (3, 11) <= version < (3, 15)
        and bits == 64
        and implementation == "CPython"
        and not free_threaded
    )


def probe():
    bits = 8 * struct.calcsize("P")
    implementation = platform.python_implementation()
    free_threaded = bool(sysconfig.get_config_var("Py_GIL_DISABLED"))
    print(
        "{} {} ({}-bit{}) at {}".format(
            implementation,
            platform.python_version(),
            bits,
            ", free-threaded" if free_threaded else "",
            sys.executable,
        )
    )
    if not compatible(sys.version_info[:2], bits, implementation, free_threaded):
        print("Skipping. Requires standard 64-bit CPython 3.11 through 3.14.")
        return False
    return True


def create(folder):
    backup = None
    if folder.exists():
        if not folder.is_dir() or not (folder / "pyvenv.cfg").is_file():
            raise RuntimeError("Unrecognized .venv folder. Move it aside manually before retrying.")
        index = 1
        while True:
            backup = folder.with_name(".venv.previous-{}".format(index))
            if not backup.exists():
                break
            index += 1
        folder.rename(backup)
        print("Previous environment preserved at {}".format(backup), flush=True)
    try:
        subprocess.check_call([sys.executable, "-I", "-m", "venv", str(folder)])
    except (OSError, subprocess.CalledProcessError):
        if backup:
            if folder.exists():
                folder.rename(backup.with_name(backup.name + ".incomplete"))
            backup.rename(folder)
        raise


def dependencies():
    expected = "6.10.2" if sys.version_info[:2] >= (3, 14) else "6.8.3"
    command = [
        sys.executable,
        "-I",
        "-c",
        "import PySide6.QtWidgets, PySide6.QtSvg, sys; sys.platform != 'win32' or __import__('winrt.windows.media.control'); "
        "sys.exit(PySide6.__version__ != {!r})".format(expected),
    ]
    if subprocess.call(command, stderr=subprocess.DEVNULL) == 0:
        return
    print("Installing Windows media support and Qt {} into the project environment...".format(expected), flush=True)
    subprocess.check_call(
        [sys.executable, "-I", "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")]
    )
    subprocess.check_call(command)


if __name__ == "__main__":
    try:
        action = sys.argv[1]
        if action == "probe":
            sys.exit(0 if probe() else 1)
        if action == "create":
            create(ENV)
        elif action == "dependencies":
            dependencies()
        else:
            sys.exit("Unknown setup step.")
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit("Setup step {} failed. {}".format(action, error))
