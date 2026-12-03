from pathlib import Path

from PyInstaller.utils.hooks.qt import add_qt6_dependencies


hiddenimports, binaries, datas = add_qt6_dependencies(__file__)

_UNUSED_PLUGINS = {
    "qdirect2d.dll",
    "qgif.dll",
    "qicns.dll",
    "qico.dll",
    "qminimal.dll",
    "qmodernwindowsstyle.dll",
    "qnetworklistmanager.dll",
    "qpdf.dll",
    "qsvg.dll",
    "qsvgicon.dll",
    "qtga.dll",
    "qtiff.dll",
    "qtvirtualkeyboardplugin.dll",
    "qwbmp.dll",
    "qwebp.dll",
}

# The application only needs the Windows platform plugin and JPEG/PNG image support.
# Filtering before PyInstaller's binary dependency pass also removes the Qt DLLs that
# belong exclusively to these unused image, keyboard, and style plugins.
binaries = [entry for entry in binaries if Path(entry[0]).name.lower() not in _UNUSED_PLUGINS]
