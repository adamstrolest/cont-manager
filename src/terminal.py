import ctypes
import os
from PyQt5.QtWidgets import QWidget, QVBoxLayout
from PyQt5.QtCore import Qt
from PyQt5 import sip

lib_path = os.path.join(os.path.dirname(__file__), "libtermbridge.so")
_lib = ctypes.CDLL(lib_path)

_lib.terminal_init.argtypes = []
_lib.terminal_init.restype = None

_lib.terminal_create.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_char_p]
_lib.terminal_create.restype = ctypes.c_void_p

_lib.terminal_send.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
_lib.terminal_send.restype = None

_lib.terminal_close.argtypes = [ctypes.c_void_p]
_lib.terminal_close.restype = None

_init_done = False


def _ensure_init():
    global _init_done
    if not _init_done:
        _lib.terminal_init()
        _init_done = True


class TerminalWidget(QWidget):
    def __init__(self, container_name: str, shell: str = "/bin/sh", parent=None):
        super().__init__(parent)
        self._name = container_name
        _ensure_init()

        parent_ptr = ctypes.c_void_p(sip.unwrapinstance(self))
        self._ptr = _lib.terminal_create(container_name.encode(), parent_ptr, shell.encode())
        if not self._ptr:
            raise RuntimeError(f"Failed to create terminal for {container_name}")

        child = sip.wrapinstance(int(self._ptr), QWidget)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(child)

    def send_text(self, text: str):
        data = text.encode("utf-8")
        _lib.terminal_send(self._ptr, data, len(data))

    def close_terminal(self):
        if self._ptr:
            _lib.terminal_close(self._ptr)
            self._ptr = None
