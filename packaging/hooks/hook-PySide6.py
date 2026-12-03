from PyInstaller.utils.hooks import check_requirement
from PyInstaller.utils.hooks.qt import ensure_single_qt_bindings_package, pyside6_library_info


ensure_single_qt_bindings_package("PySide6")

hiddenimports = ["shiboken6", "inspect"]
if pyside6_library_info.version is not None and check_requirement("PySide6 >= 6.4.0"):
    hiddenimports.append("PySide6.support.deprecated")

# The standard hook bundles optional ANGLE/OpenGL software renderer DLLs.
# This Widgets-only program does not use them; omitting them saves about 20 MB.
binaries = []
