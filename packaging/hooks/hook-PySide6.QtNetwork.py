# The application does not use Qt networking. PySide6 imports this module only
# to probe optional TLS support during initialization, and tolerates ImportError.
hiddenimports = []
binaries = []
datas = []
