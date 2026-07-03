from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton,
    QProgressBar, QPlainTextEdit, QLabel, QMessageBox,
)
from PyQt5.QtCore import Qt, QProcess
from PyQt5.QtGui import QTextCursor, QFont


class CreateProgressDialog(QDialog):
    def __init__(self, name, image, config, parent=None):
        super().__init__(parent)
        self.container_name = name
        self.image = image
        self.config = config or {}
        self._success = False
        self._result_msg = ""
        self._process = QProcess(self)
        self._init_ui()
        self._start()

    def _init_ui(self):
        self.setWindowTitle(f"Creating {self.container_name}...")
        self.setMinimumSize(550, 350)
        self.setModal(True)

        layout = QVBoxLayout(self)

        self.status_label = QLabel(f"Downloading {self.image} for '{self.container_name}'...")
        layout.addWidget(self.status_label)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setValue(0)
        layout.addWidget(self.progress)

        self.output_log = QPlainTextEdit()
        self.output_log.setReadOnly(True)
        self.output_log.setFont(QFont("Monospace", 9))
        self.output_log.setMaximumBlockCount(500)
        layout.addWidget(self.output_log)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self._cancel)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)

    def _start(self):
        self._process.setProcessChannelMode(QProcess.MergedChannels)
        self._process.readyReadStandardOutput.connect(self._read_output)
        self._process.finished.connect(self._on_finished)

        distro, release = self._parse_image(self.image)
        arch = self.config.get("arch", "amd64")
        args = [
            "lxc-create", "-n", self.container_name,
            "-t", "download", "--",
            "-d", distro, "-a", arch,
        ]
        if release:
            args.extend(["-r", release])

        self._process.start("pkexec", args)

    def _parse_image(self, image_str):
        parts = image_str.split(":")
        return parts[0] if parts else "ubuntu", parts[1] if len(parts) > 1 else ""

    def _read_output(self):
        data = self._process.readAllStandardOutput()
        text = bytes(data).decode("utf-8", errors="replace")
        cursor = self.output_log.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.insertText(text)
        self.output_log.setTextCursor(cursor)
        self.output_log.ensureCursorVisible()

        progress_line = self._find_progress(text)
        if progress_line is not None:
            self.progress.setRange(0, 100)
            self.progress.setValue(progress_line)

    def _find_progress(self, text):
        import re
        m = re.search(r"(\d{1,3})%", text)
        if m:
            return int(m.group(1))
        return None

    def _on_finished(self, exit_code, exit_status):
        if exit_code == 0:
            self._apply_config()
            self._success = True
            self._result_msg = f"Container '{self.container_name}' created."
            self.status_label.setText("Done!")
            self.progress.setRange(0, 100)
            self.progress.setValue(100)
            self.cancel_btn.setText("Close")
            self.cancel_btn.clicked.disconnect()
            self.cancel_btn.clicked.connect(self.accept)
        else:
            self._success = False
            self._result_msg = f"Creation failed (exit code {exit_code})"
            self.status_label.setText("Failed!")
            self.progress.setRange(0, 1)
            self.progress.setValue(0)
            self.cancel_btn.setText("Close")
            self.cancel_btn.clicked.disconnect()
            self.cancel_btn.clicked.connect(self.reject)

    def _apply_config(self):
        if not self.config:
            return
        import subprocess, os, tempfile
        config_file = f"/var/lib/lxc/{self.container_name}/config"
        lines = []
        for k, v in self.config.items():
            lxc_key = self._map_key(k)
            if lxc_key:
                val = v.replace("MB", "M") if "memory" in k else v
                lines.append(f"{lxc_key} = {val}")
        if not lines:
            return
        header = "\n# Container Manager config\n"
        body = "\n".join(lines)
        cmd = f"printf '%s' '{header}{body}\n' >> '{config_file}'"
        subprocess.run(["pkexec", "sh", "-c", cmd], timeout=30)

    def _map_key(self, key):
        m = {
            "limits.memory": "lxc.cgroup.memory.limit_in_bytes",
            "limits.cpu": "lxc.cgroup.cpuset.cpus",
            "security.privileged": "lxc.privileged",
            "security.nesting": "lxc.nesting",
        }
        return m.get(key)

    def _cancel(self):
        if self._process.state() != QProcess.NotRunning:
            self._process.terminate()
            import subprocess
            subprocess.run(["pkexec", "lxc-destroy", "-n", self.container_name, "-f"],
                           capture_output=True, timeout=30)
        self.reject()

    def result(self):
        return self._success, self._result_msg
