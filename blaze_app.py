import os
import sys
from pathlib import Path

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QHeaderView,
    QLabel,
    QMainWindow,
    QPushButton,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from blaze_config import load_config
from comfy_client import (
    ComfyClientError,
    check_connection,
    extract_output_files,
    get_history,
    submit_job,
)
from job_store import (
    create_job,
    get_job,
    load_jobs,
    load_submitted_jobs,
    update_job_fields,
    update_job_status,
)
from presence import PresenceIndicator

BLAZE_ROOT = Path(os.environ["APPDATA"]) / "BlazeImageSystem"


class BlazeWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Blaze Image System")

        self.config = load_config()

        self.status = QStatusBar()
        self.setStatusBar(self.status)

        self.presence = PresenceIndicator("o IDLE")
        self.status.addPermanentWidget(self.presence)

        layout = QVBoxLayout()

        layout.addWidget(QLabel("Prompt:"))
        self.prompt_input = QTextEdit()
        layout.addWidget(self.prompt_input)

        layout.addWidget(QLabel("Negative prompt:"))
        self.negative_input = QTextEdit()
        layout.addWidget(self.negative_input)

        self.queue_btn = QPushButton("Add to queue")
        self.queue_btn.clicked.connect(self.add_job)
        layout.addWidget(self.queue_btn)

        self.refresh_btn = QPushButton("Refresh job list")
        self.refresh_btn.clicked.connect(self.load_jobs_into_table)
        layout.addWidget(self.refresh_btn)

        self.check_comfy_btn = QPushButton("Check ComfyUI connection")
        self.check_comfy_btn.clicked.connect(self.check_comfy_connection)
        layout.addWidget(self.check_comfy_btn)

        self.submit_btn = QPushButton("Submit selected job to ComfyUI")
        self.submit_btn.clicked.connect(self.submit_selected_job)
        layout.addWidget(self.submit_btn)

        self.poll_btn = QPushButton("Poll submitted jobs now")
        self.poll_btn.clicked.connect(self.poll_submitted_jobs)
        layout.addWidget(self.poll_btn)

        layout.addWidget(QLabel("Job queue:"))
        self.job_table = QTableWidget(0, 4)
        self.job_table.setHorizontalHeaderLabels(
            ["ID", "Prompt (first 40 chars)", "Status", "Output files"]
        )
        self.job_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.job_table.itemSelectionChanged.connect(self.preview_selected_job)
        layout.addWidget(self.job_table)

        layout.addWidget(QLabel("Output preview:"))
        self.preview_label = QLabel("Select a completed job to preview output.")
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumHeight(280)
        self.preview_label.setStyleSheet("border: 1px solid #808080; background: #202020;")
        layout.addWidget(self.preview_label)

        self.preview_file_label = QLabel("")
        layout.addWidget(self.preview_file_label)

        self.info_label = QLabel("")
        layout.addWidget(self.info_label)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        self.update_status("IDLE")
        self.load_jobs_into_table()

        self.poll_timer = QTimer(self)
        self.poll_timer.setInterval(3000)
        self.poll_timer.timeout.connect(self.poll_submitted_jobs)
        self.poll_timer.start()

    def update_status(self, state: str):
        self.presence.set_presence(state)
        self.status.showMessage(
            f"State: {state} | Data: {BLAZE_ROOT} | ComfyUI: {self.config['comfyui_path']}"
        )

    def add_job(self):
        prompt = self.prompt_input.toPlainText().strip()
        negative = self.negative_input.toPlainText().strip()
        if not prompt:
            self.info_label.setText("Prompt cannot be empty.")
            return

        job = create_job(prompt, negative)
        self.info_label.setText(f"Job {job['id']} created.")
        self.load_jobs_into_table()

    def load_jobs_into_table(self):
        jobs = load_jobs()
        self.job_table.setRowCount(0)
        for j in jobs:
            r = self.job_table.rowCount()
            self.job_table.insertRow(r)
            self.job_table.setItem(r, 0, QTableWidgetItem(j["id"]))
            short_prompt = (j["prompt"][:40] + "...") if len(j["prompt"]) > 40 else j["prompt"]
            self.job_table.setItem(r, 1, QTableWidgetItem(short_prompt))
            self.job_table.setItem(r, 2, QTableWidgetItem(j["status"]))
            output_files = j.get("output_files", [])
            output_text = ", ".join(output_files[:2])
            if len(output_files) > 2:
                output_text += f" (+{len(output_files) - 2} more)"
            self.job_table.setItem(r, 3, QTableWidgetItem(output_text))

    def clear_preview(self, message: str):
        self.preview_label.setPixmap(QPixmap())
        self.preview_label.setText(message)
        self.preview_file_label.setText("")

    def resolve_output_path(self, output_file: str) -> Path:
        comfy_output = Path(self.config["comfyui_path"]) / "output"
        normalized = output_file.replace("\\", "/").strip("/")
        parts = [p for p in normalized.split("/") if p]
        return comfy_output.joinpath(*parts)

    def preview_selected_job(self):
        job_id = self.selected_job_id()
        if not job_id:
            self.clear_preview("Select a completed job to preview output.")
            return

        job = get_job(job_id)
        if not job:
            self.clear_preview("Job file not found.")
            return

        output_files = job.get("output_files", [])
        if not output_files:
            self.clear_preview("No output files for this job yet.")
            return

        image_path = self.resolve_output_path(output_files[0])
        if not image_path.exists():
            self.clear_preview(f"Output not found: {image_path}")
            return

        pixmap = QPixmap(str(image_path))
        if pixmap.isNull():
            self.clear_preview(f"Could not load image: {image_path.name}")
            return

        scaled = pixmap.scaled(
            self.preview_label.width(),
            self.preview_label.height(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self.preview_label.setText("")
        self.preview_label.setPixmap(scaled)
        self.preview_file_label.setText(str(image_path))

    def selected_job_id(self):
        items = self.job_table.selectedItems()
        if not items:
            return None

        row = items[0].row()
        job_id_item = self.job_table.item(row, 0)
        if not job_id_item:
            return None
        return job_id_item.text()

    def check_comfy_connection(self):
        self.update_status("BUSY")
        try:
            stats = check_connection(self.config)
            os_name = stats.get("system", {}).get("os", "unknown")
            self.info_label.setText(f"ComfyUI online. Host OS: {os_name}")
            self.update_status("IDLE")
        except Exception as exc:
            self.info_label.setText(f"ComfyUI connection failed: {exc}")
            self.update_status("ERROR")

    def submit_selected_job(self):
        job_id = self.selected_job_id()
        if not job_id:
            self.info_label.setText("Select a job row first.")
            return

        job = get_job(job_id)
        if not job:
            self.info_label.setText("Could not load selected job from disk.")
            return

        self.update_status("BUSY")
        try:
            update_job_status(job_id, "submitting")
            result = submit_job(job, self.config)
            update_job_fields(
                job_id,
                {
                    "status": "submitted",
                    "comfy_prompt_id": result["prompt_id"],
                },
            )
            self.info_label.setText(
                f"Submitted {job_id} to ComfyUI. prompt_id={result['prompt_id']}"
            )
            self.update_status("IDLE")
        except ComfyClientError as exc:
            update_job_fields(job_id, {"status": "error", "error": str(exc)})
            self.info_label.setText(f"Submit failed: {exc}")
            self.update_status("ERROR")
        except Exception as exc:
            update_job_fields(job_id, {"status": "error", "error": str(exc)})
            self.info_label.setText(f"Submit failed: {exc}")
            self.update_status("ERROR")
        finally:
            self.load_jobs_into_table()

    def poll_submitted_jobs(self):
        submitted_jobs = load_submitted_jobs()
        if not submitted_jobs:
            return

        changed = False
        for job in submitted_jobs:
            job_id = job.get("id")
            prompt_id = job.get("comfy_prompt_id")
            if not job_id or not prompt_id:
                continue

            try:
                history = get_history(prompt_id, self.config)
                output_files = extract_output_files(history, prompt_id)
                if output_files:
                    update_job_fields(
                        job_id,
                        {
                            "status": "completed",
                            "output_files": output_files,
                        },
                    )
                    self.info_label.setText(
                        f"Job {job_id} completed. Files: {', '.join(output_files[:2])}"
                    )
                    changed = True
            except Exception:
                # Ignore transient API errors during polling to keep the UI responsive.
                continue

        if changed:
            self.load_jobs_into_table()
            self.preview_selected_job()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.preview_label.pixmap() is not None and not self.preview_label.pixmap().isNull():
            self.preview_selected_job()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = BlazeWindow()
    win.resize(800, 600)
    win.show()
    sys.exit(app.exec())
