import os
import subprocess
import sys

def build():
    vswhere = os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                           "Microsoft Visual Studio", "Installer", "vswhere.exe")
    if not os.path.exists(vswhere):
        print("[ОШИБКА] vswhere.exe не найден. Проверь установку Visual Studio.")
        return

    cmd_find = [
        vswhere, "-latest", "-products", "*",
        "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
        "-property", "installationPath"
    ]
    vs_path = subprocess.check_output(cmd_find, text=True).strip()
    if not vs_path:
        print("[ОШИБКА] В Visual Studio не установлен компонент C++.")
        return

    vcvars = os.path.join(vs_path, "VC", "Auxiliary", "Build", "vcvars64.bat")
    print("[1/3] Компиляция dave_core.dll...")
    compile_cmd = f'"{vcvars}" && cl /nologo /O2 /LD /EHsc dave_core.cpp /Fe:dave_core.dll'
    res = subprocess.run(compile_cmd, shell=True)
    if res.returncode != 0:
        print("[ОШИБКА] Сбой при компиляции C++.")
        return

    for ext in ("dave_core.obj", "dave_core.lib", "dave_core.exp"):
        if os.path.exists(ext):
            os.remove(ext)

    print("[2/3] Проверка связки Python + C++...")
    import dave_bridge
    print(f"[OK] C++ ускоритель активен: {dave_bridge.IS_CPP}")

    print("[3/3] Настройка расширения .dave...")
    subprocess.run([sys.executable, "main.py", "--install"])
    print("\n[ГОТОВО] Сборка завершена!")

if __name__ == "__main__":
    build()
