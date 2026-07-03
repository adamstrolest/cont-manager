import os
import subprocess
import threading

from PyQt5.QtWidgets import (
    QMainWindow, QTabWidget, QMessageBox,
    QListWidget, QListWidgetItem, QVBoxLayout, QWidget,
    QPushButton, QLabel, QStatusBar,
    QApplication, QDockWidget, QToolBar, QAction, QComboBox
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QSize
from PyQt5.QtGui import QIcon, QFont

from .lxc_backend import list_containers, create_container, delete_container, start_container, stop_container
from .wizard import CreateWizard
from .terminal import TerminalWidget
from .create_dialog import CreateProgressDialog


ASSETS_DIR = os.path.join(os.path.dirname(__file__), "..", "assetes")

DISTRO_ICON_MAP = {
    "ubuntu":       "ubuntu.svg",
    "debian":       "deb.svg",
    "fedora":       "fed.svg",
    "archlinux":    "arch.svg",
    "alpine":       "alpine.svg",
    "centos":       "centos.svg",
    "opensuse":     "opensuse.svg",
    "gentoo":       "gentoo.svg",
    "rockylinux":   "rocky.svg",
    "almalinux":    "alma.svg",
    "kali":         "kali.svg",
    "devuan":       "devuan.svg",
    "voidlinux":    "void.svg",
    "oracle":       "oracle.svg",
    "slackware":    "slackware.svg",
    "openmandriva": "openmandriva.svg",
    "altlinux":     "altlinux.svg",
}


class ContainerPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        self.refresh_btn = QPushButton("\u21bb Refresh")
        self.refresh_btn.setFixedHeight(32)
        layout.addWidget(self.refresh_btn)

        self.list_widget = QListWidget()
        self.list_widget.setAlternatingRowColors(True)
        self.list_widget.setIconSize(QSize(48, 48))
        self.list_widget.setSpacing(2)
        self.list_widget.setStyleSheet("""
            QListWidget {
                background-color: #ffffff;
                border: 1px solid #e5e7eb;
                font-size: 12px;
            }
            QListWidget::item {
                padding: 6px 8px;
                min-height: 56px;
            }
            QListWidget::item:selected {
                background-color: #eff6ff;
                border-left: 3px solid #3b82f6;
            }
            QListWidget::item:hover {
                background-color: #f0f9ff;
            }
        """)
        layout.addWidget(self.list_widget)

    def refresh(self, containers):
        self.list_widget.clear()
        for c in containers:
            icon_file = DISTRO_ICON_MAP.get(c.get("distro", ""))
            icon = None
            if icon_file:
                path = os.path.join(ASSETS_DIR, icon_file)
                if os.path.exists(path):
                    icon = QIcon(path)

            text = f"{c['name']}  [{c['status']}]"
            if c["status"] == "Running" and c.get("ipv4"):
                text += f"  ({c['ipv4']})"

            item = QListWidgetItem(text)
            if icon:
                item.setIcon(icon)
            item.setData(Qt.UserRole, c)

            font = QFont()
            font.setPointSize(12)
            font.setBold(True)
            item.setFont(font)

            self.list_widget.addItem(item)

    def selected_container(self):
        item = self.list_widget.currentItem()
        if item:
            return item.data(Qt.UserRole)
        return None


class MainWindow(QMainWindow):
    refresh_done = pyqtSignal(object)
    refresh_failed = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Container Manager")
        self.setMinimumSize(900, 600)

        self.refresh_done.connect(self._refresh_done)
        self.refresh_failed.connect(self._refresh_error)

        self._init_toolbar()
        self._init_container_dock()
        self._init_central()

        self.statusBar().showMessage("Ready")
        self._refresh()

    def _init_toolbar(self):
        toolbar = QToolBar("Actions")
        toolbar.setMovable(False)

        self.create_act = QAction("+ Create", self)
        self.create_act.setToolTip("Create a new container")
        self.create_act.triggered.connect(self._open_wizard)
        toolbar.addAction(self.create_act)

        self.start_act = QAction("\u25B6 Start", self)
        self.start_act.setToolTip("Start selected container")
        self.start_act.triggered.connect(self._start_container)
        toolbar.addAction(self.start_act)

        self.stop_act = QAction("\u25A0 Stop", self)
        self.stop_act.setToolTip("Stop selected container")
        self.stop_act.triggered.connect(self._stop_container)
        toolbar.addAction(self.stop_act)

        self.delete_act = QAction("\U0001F5D1 Delete", self)
        self.delete_act.setToolTip("Delete selected container")
        self.delete_act.triggered.connect(self._delete_container)
        toolbar.addAction(self.delete_act)

        toolbar.addSeparator()

        self.toggle_dock_act = QAction("\u2630 Containers", self)
        self.toggle_dock_act.setCheckable(True)
        self.toggle_dock_act.setChecked(True)
        self.toggle_dock_act.setToolTip("Toggle container panel")
        self.toggle_dock_act.triggered.connect(self._toggle_dock)
        toolbar.addAction(self.toggle_dock_act)

        toolbar.addSeparator()

        shell_lbl = QLabel(" Shell: ")
        toolbar.addWidget(shell_lbl)
        self.shell_combo = QComboBox()
        self.shell_combo.addItems(["Auto", "bash", "zsh", "sh"])
        self.shell_combo.setFixedWidth(100)
        self.shell_combo.setToolTip("Terminal shell (Auto = detect zsh/bash if available)")
        toolbar.addWidget(self.shell_combo)

        self.addToolBar(toolbar)

    def _init_container_dock(self):
        self.container_panel = ContainerPanel()

        self.dock = QDockWidget("Containers", self)
        self.dock.setWidget(self.container_panel)
        self.dock.setFeatures(QDockWidget.DockWidgetClosable | QDockWidget.DockWidgetMovable)
        self.dock.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        self.dock.setMinimumWidth(220)
        self.dock.resize(280, 400)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.dock)

        self.container_panel.refresh_btn.clicked.connect(self._refresh)
        self.container_panel.list_widget.itemDoubleClicked.connect(self._open_terminal)

    def _init_central(self):
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self._close_tab)
        self.tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: none;
            }
            QTabBar::tab {
                padding: 6px 16px;
                min-height: 28px;
            }
        """)
        self.setCentralWidget(self.tab_widget)

        welcome = QLabel("Double-click a container to open a terminal")
        welcome.setAlignment(Qt.AlignCenter)
        welcome.setStyleSheet("color: #64748b; font-size: 16px;")
        self.tab_widget.addTab(welcome, "Welcome")

    def _toggle_dock(self):
        self.dock.setVisible(self.toggle_dock_act.isChecked())

    def _refresh(self):
        self.statusBar().showMessage("Refreshing...")
        self._refresh_pending = True
        t = threading.Thread(target=self._refresh_worker, daemon=True)
        t.start()
        QTimer.singleShot(10000, self._refresh_timeout)

    def _refresh_worker(self):
        try:
            containers = list_containers()
            self.refresh_done.emit(containers)
        except Exception as e:
            self.refresh_failed.emit(str(e))

    def _refresh_done(self, containers):
        self._refresh_pending = False
        self.container_panel.refresh(containers)
        self.statusBar().showMessage(f"Found {len(containers)} containers", 3000)

    def _refresh_error(self, msg):
        self._refresh_pending = False
        self.statusBar().showMessage(f"Refresh failed: {msg}")

    def _refresh_timeout(self):
        if self._refresh_pending:
            self._refresh_pending = False
            self.statusBar().showMessage("Refresh timed out — LXC commands may need root")

    def _open_wizard(self):
        wizard = CreateWizard(self)
        if not wizard.exec_():
            return
        info = wizard.get_container_info()
        dialog = CreateProgressDialog(
            info["name"], info["image"], info["config"], self,
        )
        dialog.exec_()
        ok, msg = dialog.result()
        if ok:
            QMessageBox.information(self, "Success", msg)
            self._refresh()
        else:
            QMessageBox.warning(self, "Error", f"Failed to create container:\n{msg}")

    def _delete_container(self):
        c = self.container_panel.selected_container()
        if not c:
            QMessageBox.information(self, "Info", "Select a container first.")
            return
        reply = QMessageBox.question(
            self, "Delete Container",
            f"Are you sure you want to delete container '{c['name']}'?\nThis action cannot be undone.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                delete_container(c["name"])
                self._refresh()
                QMessageBox.information(self, "Success", f"Container '{c['name']}' deleted successfully.")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to delete container: {str(e)}")

    def _start_container(self):
        c = self.container_panel.selected_container()
        if not c:
            QMessageBox.information(self, "Info", "Select a container first.")
            return
        try:
            start_container(c["name"])
            self._refresh()
            QMessageBox.information(self, "Success", f"Container '{c['name']}' started successfully.")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to start container: {str(e)}")

    def _stop_container(self):
        c = self.container_panel.selected_container()
        if not c:
            QMessageBox.information(self, "Info", "Select a container first.")
            return
        reply = QMessageBox.question(
            self, "Stop Container",
            f"Are you sure you want to stop container '{c['name']}'?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                stop_container(c["name"])
                self._refresh()
                QMessageBox.information(self, "Success", f"Container '{c['name']}' stopped successfully.")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to stop container: {str(e)}")

    def _close_tab(self, index):
        if index == 0 and self.tab_widget.tabText(index) == "Welcome":
            return
        self.tab_widget.removeTab(index)

    def _detect_shell(self, name):
        for shell in ["zsh", "bash"]:
            r = subprocess.run(
                ["lxc-attach", "-n", name, "--", "which", shell],
                capture_output=True, timeout=5
            )
            if r.returncode == 0:
                return f"/bin/{shell}"
        return "/bin/sh"

    def _open_terminal(self):
        c = self.container_panel.selected_container()
        if not c:
            return
        shell_choice = self.shell_combo.currentText()
        if shell_choice == "Auto":
            shell = self._detect_shell(c["name"])
        else:
            shell = f"/bin/{shell_choice}"
        if self.tab_widget.count() == 1 and self.tab_widget.tabText(0) == "Welcome":
            self.tab_widget.removeTab(0)
        tab_index = self.tab_widget.addTab(
            TerminalWidget(c["name"], shell), f"{c['name']} Terminal"
        )
        self.tab_widget.setCurrentIndex(tab_index)
