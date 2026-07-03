import os

from PyQt5.QtWidgets import (
    QWizard, QWizardPage, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QTextEdit, QListWidget, QListWidgetItem,
    QFormLayout, QSpinBox, QCheckBox, QGroupBox,
    QComboBox,
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap, QIcon


ASSETS_DIR = os.path.join(os.path.dirname(__file__), "..", "assetes")

DISTROS = [
    ("Ubuntu",       "ubuntu.svg",      "ubuntu"),
    ("Debian",       "deb.svg",         "debian"),
    ("Fedora",       "fed.svg",         "fedora"),
    ("Arch Linux",   "arch.svg",        "archlinux"),
    ("Alpine",       "alpine.svg",      "alpine"),
    ("CentOS",       "centos.svg",      "centos"),
    ("openSUSE",     "opensuse.svg",    "opensuse"),
    ("Gentoo",       "gentoo.svg",      "gentoo"),
    ("Rocky Linux",  "rocky.svg",       "rockylinux"),
    ("AlmaLinux",    "alma.svg",        "almalinux"),
    ("Kali Linux",   "kali.svg",        "kali"),
    ("Devuan",       "devuan.svg",      "devuan"),
    ("Void Linux",   "void.svg",        "voidlinux"),
    ("Oracle Linux", "oracle.svg",      "oracle"),
    ("Slackware",    "slackware.svg",   "slackware"),
    ("OpenMandriva", "openmandriva.svg","openmandriva"),
    ("ALT Linux",    "altlinux.svg",    "altlinux"),
]

ARCHES = [
    ("amd64", "amd64 - x86_64"),
    ("i386", "i386 - x86 (32-bit)"),
    ("arm64", "arm64 - AArch64"),
    ("armhf", "armhf - ARM (32-bit)"),
]

VERSIONS = {
    "ubuntu":       ["noble (24.04)", "jammy (22.04)", "focal (20.04)"],
    "debian":       ["bookworm (12)", "bullseye (11)", "trixie (13)"],
    "fedora":       ["41", "40", "39"],
    "archlinux":    ["current"],
    "alpine":       ["3.21", "3.20", "3.19", "edge"],
    "centos":       ["9-stream", "8-stream"],
    "opensuse":     ["Leap 15.6", "Tumbleweed"],
    "gentoo":       ["current"],
    "rockylinux":   ["9", "8"],
    "almalinux":    ["9", "8"],
    "kali":         ["current", "rolling"],
    "devuan":       ["daedalus (5)", "chimaera (4)"],
    "voidlinux":    ["current"],
    "oracle":       ["9", "8"],
    "slackware":    ["15.0", "current"],
    "openmandriva": ["Rock 6.0", "ROME"],
    "altlinux":     ["p10", "sisyphus"],
}


class WelcomePage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Welcome to Container Manager")
        self.setSubTitle("Create a new LXC container with ease.")
        layout = QVBoxLayout()
        lbl = QLabel(
            "This wizard will guide you through creating a new LXC container.\n\n"
            "You will be asked to:\n"
            "  - Choose a name and description\n"
            "  - Select a Linux distribution and version\n"
            "  - Configure container resources\n"
            "  - Review and finish"
        )
        lbl.setWordWrap(True)
        layout.addWidget(lbl)
        self.setLayout(layout)


class NamePage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Container Name & Description")
        self.setSubTitle("Give your container a name and optional description.")

        layout = QFormLayout()
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g. my-web-server")
        layout.addRow("Container Name:", self.name_edit)

        self.desc_edit = QTextEdit()
        self.desc_edit.setPlaceholderText("Optional description...")
        self.desc_edit.setMaximumHeight(80)
        layout.addRow("Description:", self.desc_edit)

        self.setLayout(layout)
        self.registerField("container_name*", self.name_edit)

    def validatePage(self):
        name = self.name_edit.text().strip()
        if not name:
            return False
        import re
        if not re.match(r"^[a-zA-Z0-9][a-zA-Z0-9\-]*$", name):
            self.name_edit.setStyleSheet("border: 1px solid red;")
            return False
        self.name_edit.setStyleSheet("")
        return True


class DistroPage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Distribution & Version")
        self.setSubTitle("Select the Linux distribution and version.")

        main_layout = QVBoxLayout()

        icon_row = QHBoxLayout()
        icon_row.addStretch()
        self.icon_preview = QLabel()
        self.icon_preview.setFixedSize(64, 64)
        icon_row.addWidget(self.icon_preview)
        main_layout.addLayout(icon_row)

        distro_layout = QVBoxLayout()
        self.distro_combo = QComboBox()
        self.distro_keys = []
        self.distro_icons = {}

        for name, icon_file, key in DISTROS:
            icon_path = os.path.join(ASSETS_DIR, icon_file)
            pix = QPixmap(icon_path) if os.path.exists(icon_path) else None
            self.distro_icons[key] = pix
            icon = QIcon(icon_path) if pix else QIcon()
            self.distro_combo.addItem(icon, name, key)
            self.distro_keys.append(key)

        distro_layout.addWidget(self.distro_combo)

        main_layout.addLayout(distro_layout)

        self.version_list = QListWidget()
        main_layout.addWidget(QLabel("Version:"))
        main_layout.addWidget(self.version_list)

        self.setLayout(main_layout)

        self.distro_combo.currentIndexChanged.connect(self._on_distro_changed)
        self._on_distro_changed()

    def _on_distro_changed(self):
        self._update_icon()
        self._update_versions()

    def _update_icon(self):
        selected = self._selected_distro()
        pix = self.distro_icons.get(selected)
        if pix:
            self.icon_preview.setPixmap(
                pix.scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
        else:
            self.icon_preview.clear()

    def _update_versions(self):
        self.version_list.clear()
        selected = self._selected_distro()
        for ver in VERSIONS.get(selected, []):
            item = QListWidgetItem(ver)
            self.version_list.addItem(item)
        if self.version_list.count() > 0:
            self.version_list.setCurrentRow(0)
        self.version_list.updateGeometry()
        self.completeChanged.emit()

    def _selected_distro(self):
        return self.distro_combo.currentData() or ""

    def isComplete(self):
        return self.version_list.currentItem() is not None

    def get_image(self):
        distro = self._selected_distro()
        version = self.version_list.currentItem().text() if self.version_list.currentItem() else ""
        return f"{distro}:{version}"


class ConfigPage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Configuration")
        self.setSubTitle("Configure container resources.")

        layout = QFormLayout()

        self.arch_combo = QComboBox()
        for val, label in ARCHES:
            self.arch_combo.addItem(label, val)
        layout.addRow("Architecture:", self.arch_combo)

        self.memory_spin = QSpinBox()
        self.memory_spin.setRange(128, 65536)
        self.memory_spin.setValue(1024)
        self.memory_spin.setSuffix(" MB")
        layout.addRow("Memory limit:", self.memory_spin)

        self.cpu_spin = QSpinBox()
        self.cpu_spin.setRange(1, 64)
        self.cpu_spin.setValue(1)
        layout.addRow("CPU cores:", self.cpu_spin)

        self.privileged_check = QCheckBox("Run as privileged container")
        layout.addRow(self.privileged_check)

        self.nesting_check = QCheckBox("Enable container nesting")
        layout.addRow(self.nesting_check)

        self.setLayout(layout)

    def get_config(self):
        config = {}
        config["arch"] = self.arch_combo.currentData()
        config["limits.memory"] = f"{self.memory_spin.value()}MB"
        config["limits.cpu"] = str(self.cpu_spin.value())
        if self.privileged_check.isChecked():
            config["security.privileged"] = "true"
        if self.nesting_check.isChecked():
            config["security.nesting"] = "true"
        return config


class SummaryPage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Finish & Summary")
        self.setSubTitle("Review your container configuration before creation.")

        layout = QVBoxLayout()
        self.summary_label = QLabel()
        self.summary_label.setWordWrap(True)
        self.summary_label.setTextFormat(Qt.RichText)
        layout.addWidget(self.summary_label)
        self.setLayout(layout)

    def initializePage(self):
        name = self.field("container_name")
        distro = ""
        config = ""
        if self.wizard():
            dp = self.wizard().findChild(DistroPage)
            if dp:
                distro = dp.get_image()
            cp = self.wizard().findChild(ConfigPage)
            if cp:
                cfg = cp.get_config()
                config = "<br>".join(f"  <b>{k}</b>: {v}" for k, v in cfg.items())

        html = f"""
        <h3>Summary</h3>
        <table>
        <tr><td><b>Name:</b></td><td>{name}</td></tr>
        <tr><td><b>Image:</b></td><td>{distro}</td></tr>
        <tr><td><b>Config:</b></td><td>{config or '<i>defaults</i>'}</td></tr>
        </table>
        <p>Click <b>Finish</b> to create the container.</p>
        """
        self.summary_label.setText(html)


class CreateWizard(QWizard):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create Container")
        self.setMinimumSize(550, 450)
        self.setWizardStyle(QWizard.ModernStyle)

        self.addPage(WelcomePage())
        self.addPage(NamePage())
        self.addPage(DistroPage())
        self.addPage(ConfigPage())
        self.addPage(SummaryPage())

    def get_container_info(self):
        return {
            "name": self.field("container_name"),
            "image": self.findChild(DistroPage).get_image(),
            "config": self.findChild(ConfigPage).get_config(),
        }
