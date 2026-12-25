import os
import shutil
import subprocess
import sys

try:
    import PyInstaller
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)

subprocess.run([
    sys.executable, "-m", "PyInstaller",
    "--noconfirm",
    "--onefile",
    "--name", "DaveEngine",
    "--hidden-import", "fallback",
    "--hidden-import", "dave_bridge",
    "main.py",
], check=True)

for f in ("dave_core.dll", "nuke.dave"):
    if os.path.exists(f):
        shutil.copy(f, os.path.join("dist", f))

shutil.rmtree("build", ignore_errors=True)
if os.path.exists("DaveEngine.spec"):
    os.remove("DaveEngine.spec")

print("\n[ГОТОВО] Всё лежит в папке dist\\ — можно архивировать и заливать на GitHub!")
