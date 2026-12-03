#!/usr/bin/env python3
"""
AutoFlow Desktop Dropzone PDF Watcher
Monitors a dedicated folder on macOS Desktop:
  /Users/akshjain/Desktop/AutoFlow_PDF_Dropzone
Whenever any document or image is dragged & dropped into it:
  1. Detects file format (.md, .docx, .txt, .html, .png, .jpg, etc.)
  2. Converts it into a clean, viewable PDF
  3. Safely moves the original file into 'processed_originals/'
  4. Triggers a native macOS notification alert with sound
"""

import os
import sys
import time
import shutil
import subprocess
import argparse
from pathlib import Path

WATCH_DIR = "/Users/akshjain/Desktop/AutoFlow_PDF_Dropzone"
PROCESSED_DIR = os.path.join(WATCH_DIR, "processed_originals")
PID_FILE = "/tmp/autoflow_pdf_watcher.pid"
LOG_FILE = "/tmp/autoflow_pdf_watcher.log"

SUPPORTED_EXTENSIONS = {
    ".md": "markdown",
    ".txt": "text",
    ".log": "text",
    ".csv": "text",
    ".json": "text",
    ".py": "text",
    ".html": "text",
    ".htm": "text",
    ".docx": "docx",
    ".png": "image",
    ".jpg": "image",
    ".jpeg": "image",
    ".webp": "image",
    ".bmp": "image"
}


def log_message(msg: str):
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def notify_macos(title: str, message: str, sound: str = "Glass"):
    """Displays a native macOS Notification Center banner."""
    if sys.platform != "darwin":
        return
    clean_title = title.replace('"', '\\"')
    clean_msg = message.replace('"', '\\"')
    script = f'display notification "{clean_msg}" with title "{clean_title}" sound name "{sound}"'
    try:
        subprocess.run(["osascript", "-e", script], check=True, timeout=5)
    except Exception as e:
        log_message(f"Notification error: {e}")


def convert_text_or_md_to_pdf(input_path: str, output_pdf: str, is_markdown: bool = False):
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors

    styles = getSampleStyleSheet()
    title_style = styles["Title"]
    h2_style = styles["Heading2"]
    h3_style = styles["Heading3"]
    body_style = styles["Normal"]
    code_style = ParagraphStyle(
        "CodeLine",
        parent=styles["Normal"],
        fontName="Courier",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#2d3748")
    )

    doc = SimpleDocTemplate(
        output_pdf,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )
    story = []

    with open(input_path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    lines = content.split("\n")
    if is_markdown:
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("# "):
                story.append(Paragraph(stripped[2:], title_style))
            elif stripped.startswith("## "):
                story.append(Paragraph(stripped[3:], h2_style))
            elif stripped.startswith("### "):
                story.append(Paragraph(stripped[4:], h3_style))
            elif stripped.startswith("- ") or stripped.startswith("* "):
                safe_bullet = stripped[2:].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                story.append(Paragraph(f"&bull; {safe_bullet}", body_style))
            elif stripped.startswith("```"):
                continue
            elif stripped:
                safe_text = stripped.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                story.append(Paragraph(safe_text, body_style))
            story.append(Spacer(1, 4))
    else:
        base_name = os.path.basename(input_path)
        story.append(Paragraph(base_name, title_style))
        story.append(Spacer(1, 10))
        for line in lines:
            if line.strip():
                safe_line = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                story.append(Paragraph(safe_line, code_style))
            else:
                story.append(Spacer(1, 4))

    if not story:
        story.append(Paragraph("Empty Document", body_style))

    doc.build(story)


def convert_docx_to_pdf(input_path: str, output_pdf: str):
    import docx
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    doc_in = docx.Document(input_path)
    pdf_doc = SimpleDocTemplate(
        output_pdf,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )
    styles = getSampleStyleSheet()
    story = []

    for para in doc_in.paragraphs:
        text = para.text.strip()
        if not text:
            story.append(Spacer(1, 4))
            continue
        safe_text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        style_name = para.style.name.lower()
        if "heading 1" in style_name or "title" in style_name:
            story.append(Paragraph(safe_text, styles["Title"]))
        elif "heading 2" in style_name:
            story.append(Paragraph(safe_text, styles["Heading2"]))
        elif "heading 3" in style_name:
            story.append(Paragraph(safe_text, styles["Heading3"]))
        else:
            story.append(Paragraph(safe_text, styles["Normal"]))
        story.append(Spacer(1, 4))

    if not story:
        story.append(Paragraph("Empty Word Document", styles["Normal"]))

    pdf_doc.build(story)


def convert_image_to_pdf(input_path: str, output_pdf: str):
    from PIL import Image
    with Image.open(input_path) as img:
        rgb_img = img.convert("RGB")
        rgb_img.save(output_pdf, "PDF", resolution=100.0)


def process_file(file_path: str) -> bool:
    filename = os.path.basename(file_path)
    ext = os.path.splitext(filename)[1].lower()

    if ext == ".pdf" or ext not in SUPPORTED_EXTENSIONS:
        return False

    base_name = os.path.splitext(filename)[0]
    target_pdf = os.path.join(WATCH_DIR, f"{base_name}.pdf")
    doc_type = SUPPORTED_EXTENSIONS[ext]

    # Wait 0.3s to ensure file drag/copy write completed
    time.sleep(0.3)

    log_message(f"Processing dropped file: '{filename}' (type: {doc_type})")
    try:
        if doc_type == "markdown":
            convert_text_or_md_to_pdf(file_path, target_pdf, is_markdown=True)
        elif doc_type == "docx":
            convert_docx_to_pdf(file_path, target_pdf)
        elif doc_type == "image":
            convert_image_to_pdf(file_path, target_pdf)
        else:
            convert_text_or_md_to_pdf(file_path, target_pdf, is_markdown=False)

        # Move original to processed_originals
        os.makedirs(PROCESSED_DIR, exist_ok=True)
        shutil.move(file_path, os.path.join(PROCESSED_DIR, filename))

        pdf_size = os.path.getsize(target_pdf)
        log_message(f"✓ Converted '{filename}' -> '{base_name}.pdf' ({pdf_size} bytes)")

        # Fire native notification
        notify_macos(
            title="AutoFlow PDF Dropzone",
            message=f"Converted '{filename}' to '{base_name}.pdf'!",
            sound="Glass"
        )
        return True

    except Exception as e:
        log_message(f"Error converting '{filename}': {str(e)}")
        notify_macos(
            title="AutoFlow Error",
            message=f"Failed to convert '{filename}': {str(e)[:50]}",
            sound="Basso"
        )
        return False


def scan_and_process():
    os.makedirs(WATCH_DIR, exist_ok=True)
    os.makedirs(PROCESSED_DIR, exist_ok=True)

    converted_count = 0
    for item in sorted(os.listdir(WATCH_DIR)):
        item_path = os.path.join(WATCH_DIR, item)
        if not os.path.isfile(item_path):
            continue
        if item.startswith(".") or item.endswith(".pdf"):
            continue
        if process_file(item_path):
            converted_count += 1

    return converted_count


def watch_loop(poll_interval: float = 1.0):
    log_message(f"AutoFlow Desktop Dropzone Watcher started.")
    log_message(f"Monitoring folder: {WATCH_DIR}")
    notify_macos("AutoFlow Watcher Active", "Ready for file drag & drop on Desktop!", sound="Hero")

    try:
        while True:
            scan_and_process()
            time.sleep(poll_interval)
    except KeyboardInterrupt:
        log_message("Watcher stopped by user.")


def start_daemon():
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, "r") as f:
                pid = int(f.read().strip())
            os.kill(pid, 0)
            print(f"Watcher daemon is already running (PID: {pid}).")
            return
        except OSError:
            os.remove(PID_FILE)

    python_bin = sys.executable
    venv_python = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend", "venv", "bin", "python3")
    if os.path.exists(venv_python):
        python_bin = venv_python

    cmd = [python_bin, os.path.abspath(__file__), "--watch"]
    with open(LOG_FILE, "a") as log_out:
        proc = subprocess.Popen(
            cmd,
            stdout=log_out,
            stderr=log_out,
            stdin=subprocess.DEVNULL,
            start_new_session=True
        )

    with open(PID_FILE, "w") as f:
        f.write(str(proc.pid))

    print(f"✓ Started AutoFlow Dropzone Watcher Daemon (PID: {proc.pid})")
    print(f"Monitoring folder: {WATCH_DIR}")
    print(f"Logs: {LOG_FILE}")


def stop_daemon():
    if not os.path.exists(PID_FILE):
        print("No active watcher daemon found.")
        return

    try:
        with open(PID_FILE, "r") as f:
            pid = int(f.read().strip())
        import signal
        os.kill(pid, signal.SIGTERM)
        time.sleep(0.5)
        print(f"✓ Stopped watcher daemon (PID: {pid}).")
    except ProcessLookupError:
        print("Daemon was not running.")
    except Exception as e:
        print(f"Error stopping daemon: {e}")
    finally:
        if os.path.exists(PID_FILE):
            os.remove(PID_FILE)


def status_daemon():
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, "r") as f:
                pid = int(f.read().strip())
            os.kill(pid, 0)
            print(f"● AutoFlow Dropzone Watcher is RUNNING (PID: {pid})")
            print(f"  Watched Folder: {WATCH_DIR}")
            print(f"  Log File: {LOG_FILE}")
            return
        except OSError:
            pass
    print("○ AutoFlow Dropzone Watcher is STOPPED.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AutoFlow Desktop PDF Watcher")
    parser.add_argument("--watch", action="store_true", help="Run watcher loop in foreground")
    parser.add_argument("--once", action="store_true", help="Process current files once and exit")
    parser.add_argument("--start", action="store_true", help="Start background daemon")
    parser.add_argument("--stop", action="store_true", help="Stop background daemon")
    parser.add_argument("--status", action="store_true", help="Check daemon status")

    args = parser.parse_args()

    if args.start:
        start_daemon()
    elif args.stop:
        stop_daemon()
    elif args.status:
        status_daemon()
    elif args.once:
        scan_and_process()
    else:
        # Default: run watch loop
        watch_loop()
