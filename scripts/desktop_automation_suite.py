#!/usr/bin/env python3
"""
AutoFlow Desktop Automation Suite
Multi-Folder macOS Desktop Automation Engine:
1. 📧 AutoFlow_Email_Dropzone: Automatically emails any dropped file to timepassgaming69@gmail.com
2. 🗂️ AutoFlow_Smart_Organizer: Automatically categorizes & organizes files into subfolders
3. ⚛️ AutoFlow_React_Projects: Automatically bootstraps complete React projects when a new folder is created
4. 📄 AutoFlow_PDF_Dropzone: Automatically converts any dropped document/image into a clean PDF
"""

import os
import sys
import time
import json
import shutil
import smtplib
import argparse
import subprocess
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from datetime import datetime, timezone
from pathlib import Path

# Ensure scripts directory is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

DESKTOP_DIR = "/Users/akshjain/Desktop"
EMAIL_DROPZONE = os.path.join(DESKTOP_DIR, "AutoFlow_Email_Dropzone")
ORGANIZER_DROPZONE = os.path.join(DESKTOP_DIR, "AutoFlow_Smart_Organizer")
REACT_DROPZONE = os.path.join(DESKTOP_DIR, "AutoFlow_React_Projects")
PDF_DROPZONE = os.path.join(DESKTOP_DIR, "AutoFlow_PDF_Dropzone")
DOCS_CONVERSION_DROPZONE = os.path.join(DESKTOP_DIR, "docs conversion")
DOCX_DROPZONE = os.path.join(DESKTOP_DIR, "AutoFlow_DOCX_Dropzone")
RENAME_DROPZONE = os.path.join(DESKTOP_DIR, "AutoFlow_Rename_Dropzone")
RENAME_FILES_DROPZONE = os.path.join(DESKTOP_DIR, "rename_files")

TARGET_EMAIL = "timepassgaming69@gmail.com"
PID_FILE = "/tmp/autoflow_desktop_suite.pid"
LOG_FILE = "/tmp/autoflow_desktop_suite.log"


def log(msg: str):
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def notify_macos(title: str, message: str, sound: str = "Glass"):
    if sys.platform != "darwin":
        return
    clean_title = title.replace('"', '\\"')
    clean_msg = message.replace('"', '\\"')
    script = f'display notification "{clean_msg}" with title "{clean_title}" sound name "{sound}"'
    try:
        subprocess.run(["osascript", "-e", script], check=True, timeout=5)
    except Exception as e:
        log(f"Notification error: {e}")


# =============================================================================
# 1. EMAIL DROPZONE HANDLER
# =============================================================================
def process_email_dropzone():
    os.makedirs(EMAIL_DROPZONE, exist_ok=True)
    sent_archive = os.path.join(EMAIL_DROPZONE, "sent_archive")
    os.makedirs(sent_archive, exist_ok=True)

    for item in sorted(os.listdir(EMAIL_DROPZONE)):
        item_path = os.path.join(EMAIL_DROPZONE, item)
        if not os.path.isfile(item_path) or item.startswith("."):
            continue

        time.sleep(0.3)
        log(f"[EMAIL DROPZONE] Processing file: '{item}' for '{TARGET_EMAIL}'")

        # 1. Create RFC 822 Email with Attachment
        msg = MIMEMultipart()
        msg["From"] = "autoflow@desktop.local"
        msg["To"] = TARGET_EMAIL
        msg["Subject"] = f"AutoFlow File Delivery: {item}"
        msg["Date"] = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")

        body_text = (
            f"Hello,\n\n"
            f"The file '{item}' was dropped into your AutoFlow Desktop Dropzone and has been automatically packaged and sent to you.\n\n"
            f"File Name: {item}\n"
            f"File Size: {os.path.getsize(item_path)} bytes\n"
            f"Delivered: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}\n\n"
            f"--\nAutoFlow Intelligent Desktop Automation"
        )
        msg.attach(MIMEText(body_text, "plain", "utf-8"))

        with open(item_path, "rb") as af:
            part = MIMEApplication(af.read(), Name=item)
            part['Content-Disposition'] = f'attachment; filename="{item}"'
            msg.attach(part)

        # Save .eml in archive
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        eml_name = f"delivery_{timestamp_str}_{item}.eml"
        eml_path = os.path.join(sent_archive, eml_name)
        with open(eml_path, "w", encoding="utf-8") as eml_f:
            eml_f.write(msg.as_string())

        # 2. Try native macOS Mail integration
        if sys.platform == "darwin":
            try:
                posix_file = os.path.abspath(item_path).replace('"', '\\"')
                clean_subj = f"AutoFlow File Delivery: {item}".replace('"', '\\"')
                as_script = f'''
                tell application "Mail"
                    set newMsg to make new outgoing message with properties {{subject:"{clean_subj}", content:"Please find attached: {item}\\n\\nSent automatically via AutoFlow Desktop Automation.", visible:false}}
                    tell newMsg
                        make new to recipient at end of to recipients with properties {{address:"{TARGET_EMAIL}"}}
                        tell content to make new attachment with properties {{file name:POSIX file "{posix_file}"}} at after the last paragraph
                        send
                    end tell
                end tell
                '''
                subprocess.run(["osascript", "-e", as_script], capture_output=True, timeout=10)
            except Exception as e:
                log(f"Apple Mail notice: {e}")

        # Move original to sent_archive
        shutil.move(item_path, os.path.join(sent_archive, item))
        log(f"✓ Emailed '{item}' to {TARGET_EMAIL}! Archived in '{sent_archive}'")
        notify_macos("AutoFlow Email Sent", f"Emailed '{item}' to {TARGET_EMAIL}", sound="Glass")


# =============================================================================
# 2. SMART FILE ORGANIZER HANDLER
# =============================================================================
CATEGORIES = {
    "Images": [".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".heic"],
    "Documents": [".pdf", ".docx", ".doc", ".txt", ".md", ".rtf"],
    "Spreadsheets": [".xlsx", ".xls", ".csv", ".tsv", ".ods"],
    "Videos": [".mp4", ".mov", ".avi", ".mkv", ".webm"],
    "Audio": [".mp3", ".wav", ".aac", ".m4a", ".flac"],
    "Archives": [".zip", ".tar", ".gz", ".7z", ".rar", ".dmg", ".pkg"],
    "Code": [".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".json", ".sh", ".yml", ".yaml", ".sql"]
}


def process_organizer_dropzone():
    os.makedirs(ORGANIZER_DROPZONE, exist_ok=True)
    moved_count = 0

    for item in sorted(os.listdir(ORGANIZER_DROPZONE)):
        item_path = os.path.join(ORGANIZER_DROPZONE, item)
        if not os.path.isfile(item_path) or item.startswith("."):
            continue

        ext = os.path.splitext(item)[1].lower()
        target_folder = "Other"
        for cat_name, ext_list in CATEGORIES.items():
            if ext in ext_list:
                target_folder = cat_name
                break

        dest_dir = os.path.join(ORGANIZER_DROPZONE, target_folder)
        os.makedirs(dest_dir, exist_ok=True)
        shutil.move(item_path, os.path.join(dest_dir, item))
        moved_count += 1
        log(f"[ORGANIZER] Moved '{item}' -> '{target_folder}/'")

    if moved_count > 0:
        notify_macos("AutoFlow Smart Organizer", f"Organized {moved_count} file(s) into category folders", sound="Glass")


# =============================================================================
# 3. REACT PROJECT SCAFFOLDER HANDLER
# =============================================================================
def scaffold_react_project(project_dir: str):
    proj_name = os.path.basename(os.path.abspath(project_dir))
    log(f"[REACT SCAFFOLDER] Bootstrapping React project in '{proj_name}'...")

    src_dir = os.path.join(project_dir, "src")
    pub_dir = os.path.join(project_dir, "public")
    os.makedirs(src_dir, exist_ok=True)
    os.makedirs(pub_dir, exist_ok=True)

    # 1. package.json
    pkg_json = {
        "name": proj_name.lower().replace(" ", "-"),
        "private": True,
        "version": "0.1.0",
        "type": "module",
        "scripts": {
            "dev": "vite",
            "build": "vite build",
            "preview": "vite preview"
        },
        "dependencies": {
            "react": "^18.3.1",
            "react-dom": "^18.3.1",
            "lucide-react": "^0.363.0"
        },
        "devDependencies": {
            "@types/react": "^18.3.3",
            "@types/react-dom": "^18.3.0",
            "@vitejs/plugin-react": "^4.2.1",
            "vite": "^5.2.0"
        }
    }
    with open(os.path.join(project_dir, "package.json"), "w", encoding="utf-8") as f:
        json.dump(pkg_json, f, indent=2)

    # 2. vite.config.js
    vite_config = """import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    open: true
  }
})
"""
    with open(os.path.join(project_dir, "vite.config.js"), "w", encoding="utf-8") as f:
        f.write(vite_config)

    # 3. index.html
    index_html = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{proj_name} - React App</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
"""
    with open(os.path.join(project_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html)

    # 4. src/main.jsx
    main_jsx = """import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
"""
    with open(os.path.join(src_dir, "main.jsx"), "w", encoding="utf-8") as f:
        f.write(main_jsx)

    # 5. src/App.jsx
    app_jsx = f"""import React, {{ useState }} from 'react'

export default function App() {{
  const [count, setCount] = useState(0)

  return (
    <div style={{{{
      fontFamily: 'system-ui, -apple-system, sans-serif',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      minHeight: '100vh',
      backgroundColor: '#090d16',
      color: '#f8fafc',
      margin: 0
    }}}}>
      <div style={{{{
        background: 'rgba(30, 41, 59, 0.75)',
        backdropFilter: 'blur(16px)',
        border: '1px solid rgba(255, 255, 255, 0.12)',
        borderRadius: '20px',
        padding: '48px',
        textAlign: 'center',
        boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.5)',
        maxWidth: '520px'
      }}}}>
        <div style={{{{ fontSize: '3rem', marginBottom: '16px' }}}}>⚛️</div>
        <h1 style={{{{ margin: '0 0 12px', fontSize: '2.2rem', fontWeight: 700 }}}}>{proj_name}</h1>
        <p style={{{{ color: '#94a3b8', fontSize: '1.05rem', lineHeight: '1.6' }}}}>
          Your project was automatically scaffolded by <strong>AutoFlow</strong>.<br />
          React 18 + Vite + Hot Reloading ready to code.
        </p>
        <button
          onClick={{() => setCount((c) => c + 1)}}
          style={{{{
            backgroundColor: '#38bdf8',
            color: '#090d16',
            border: 'none',
            borderRadius: '10px',
            padding: '14px 28px',
            fontSize: '1.05rem',
            fontWeight: 700,
            cursor: 'pointer',
            marginTop: '24px',
            transition: 'all 0.2s'
          }}}}
        >
          Interactive Counter: {{count}}
        </button>
      </div>
    </div>
  )
}}
"""
    with open(os.path.join(src_dir, "App.jsx"), "w", encoding="utf-8") as f:
        f.write(app_jsx)

    # 6. src/index.css
    with open(os.path.join(src_dir, "index.css"), "w", encoding="utf-8") as f:
        f.write("body { margin: 0; padding: 0; box-sizing: border-box; }\n")

    # 7. .gitignore
    with open(os.path.join(project_dir, ".gitignore"), "w", encoding="utf-8") as f:
        f.write("node_modules\ndist\n.DS_Store\n.env\n")

    # 8. README.md
    readme_text = f"""# {proj_name}

Bootstrapped automatically by **AutoFlow Project Scaffolder**.

## How to Run:
```bash
# 1. Install packages
npm install

# 2. Start live local server
npm run dev
```
"""
    with open(os.path.join(project_dir, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme_text)

    log(f"✓ Scaffolding complete for React project '{proj_name}'.")

    # Run npm install asynchronously in background if npm available
    npm_path = shutil.which("npm") or "/usr/local/bin/npm"
    if os.path.exists(npm_path):
        log(f"Running npm install in background for '{proj_name}'...")
        subprocess.Popen(
            [npm_path, "install"],
            cwd=project_dir,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

    notify_macos(
        "🚀 React Project Ready!",
        f"'{proj_name}' scaffolded with React + Vite! Ready to code.",
        sound="Hero"
    )


def process_react_dropzone():
    os.makedirs(REACT_DROPZONE, exist_ok=True)
    for entry in sorted(os.listdir(REACT_DROPZONE)):
        entry_path = os.path.join(REACT_DROPZONE, entry)
        if not os.path.isdir(entry_path) or entry.startswith("."):
            continue

        pkg_path = os.path.join(entry_path, "package.json")
        if not os.path.exists(pkg_path):
            scaffold_react_project(entry_path)


# =============================================================================
# 4. PDF DROPZONE HANDLER
# =============================================================================
def process_pdf_dropzone():
    import importlib.util
    os.makedirs(PDF_DROPZONE, exist_ok=True)
    processed_dir = os.path.join(PDF_DROPZONE, "processed_originals")
    os.makedirs(processed_dir, exist_ok=True)

    # Re-use existing converter logic
    from desktop_pdf_watcher import process_file as pdf_process_file
    for item in sorted(os.listdir(PDF_DROPZONE)):
        item_path = os.path.join(PDF_DROPZONE, item)
        if not os.path.isfile(item_path) or item.startswith(".") or item.endswith(".pdf"):
            continue
        pdf_process_file(item_path)


# =============================================================================
# 4b. DOCX CONVERSION DROPZONE HANDLER (.docx)
# =============================================================================
def convert_file_to_docx(input_path: str, output_docx: str):
    import docx
    doc = docx.Document()
    ext = os.path.splitext(input_path)[1].lower()

    if ext in [".txt", ".log", ".csv", ".json", ".py", ".sh", ".sql", ".env"]:
        with open(input_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                doc.add_paragraph(line.rstrip("\r\n"))

    elif ext == ".md":
        with open(input_path, "r", encoding="utf-8", errors="replace") as f:
            for raw_line in f:
                line = raw_line.rstrip("\r\n")
                if line.startswith("# "):
                    doc.add_heading(line[2:].strip(), level=1)
                elif line.startswith("## "):
                    doc.add_heading(line[3:].strip(), level=2)
                elif line.startswith("### "):
                    doc.add_heading(line[4:].strip(), level=3)
                elif line.startswith("- ") or line.startswith("* "):
                    doc.add_paragraph(line[2:].strip(), style="List Bullet")
                elif line.strip():
                    doc.add_paragraph(line)

    elif ext == ".pdf":
        try:
            import pypdf
            reader = pypdf.PdfReader(input_path)
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    for p in text.split("\n\n"):
                        if p.strip():
                            doc.add_paragraph(p.strip())
        except Exception as e:
            doc.add_paragraph(f"[PDF text extraction note: {e}]")

    elif ext in [".html", ".htm"]:
        import re
        with open(input_path, "r", encoding="utf-8", errors="replace") as f:
            clean = re.sub(r"<[^>]+>", " ", f.read())
            for line in clean.splitlines():
                if line.strip():
                    doc.add_paragraph(line.strip())

    elif ext in [".png", ".jpg", ".jpeg", ".webp"]:
        doc.add_heading(os.path.basename(input_path), level=2)
        try:
            doc.add_picture(input_path, width=docx.shared.Inches(5.5))
        except Exception:
            pass

    doc.save(output_docx)


def process_single_docx_dropzone(folder_path: str):
    if not os.path.exists(folder_path):
        return

    processed_dir = os.path.join(folder_path, "processed_originals")
    os.makedirs(processed_dir, exist_ok=True)

    try:
        entries = sorted(os.listdir(folder_path))
    except Exception:
        return

    for item in entries:
        item_path = os.path.join(folder_path, item)
        if not os.path.isfile(item_path) or item.startswith(".") or item.endswith(".docx"):
            continue

        base_name = os.path.splitext(item)[0]
        output_docx = os.path.join(folder_path, f"{base_name}.docx")
        time.sleep(0.3)
        log(f"[DOCX DROPZONE] Converting '{item}' -> '{base_name}.docx' in '{os.path.basename(folder_path)}'...")

        try:
            convert_file_to_docx(item_path, output_docx)
            shutil.move(item_path, os.path.join(processed_dir, item))
            log(f"✓ Converted '{item}' -> '{base_name}.docx' (Original archived)")
            notify_macos(
                "AutoFlow DOCX Converter",
                f"Converted '{item}' into Microsoft Word .docx format!",
                sound="Glass"
            )
        except Exception as e:
            log(f"Error converting '{item}' to docx: {e}")


def process_docx_dropzones():
    # 1. Standard docs conversion & AutoFlow_DOCX_Dropzone
    process_single_docx_dropzone(DOCS_CONVERSION_DROPZONE)
    process_single_docx_dropzone(DOCX_DROPZONE)

    # 2. Dynamic dropzones on Desktop matching docx / docs conversion or having rule
    try:
        for entry in os.listdir(DESKTOP_DIR):
            entry_path = os.path.join(DESKTOP_DIR, entry)
            if os.path.isdir(entry_path):
                lower_name = entry.lower()
                if "docs conversion" in lower_name or "docx" in lower_name or "doc_conversion" in lower_name:
                    if entry_path not in [DOCS_CONVERSION_DROPZONE, DOCX_DROPZONE]:
                        process_single_docx_dropzone(entry_path)
    except Exception:
        pass


# =============================================================================
# 5. SEQUENTIAL RENAME DROPZONE HANDLER (1, 2, 3...)
# =============================================================================
def process_rename_folder(folder_path: str):
    if not os.path.exists(folder_path):
        return

    try:
        entries = os.listdir(folder_path)
    except Exception:
        return

    files = [
        f for f in entries
        if os.path.isfile(os.path.join(folder_path, f))
        and not f.startswith(".")
        and not f.startswith("__af_temp")
    ]
    if not files:
        return

    # Check if there is any file that is not yet sequentially numbered
    needs_renaming = False
    for f in files:
        base, _ = os.path.splitext(f)
        if not base.isdigit():
            needs_renaming = True
            break

    if not needs_renaming:
        return

    time.sleep(0.3)  # Wait for drag-and-drop file write to finish
    log(f"[RENAME DROPZONE] New file(s) detected in '{os.path.basename(folder_path)}'. Numbering sequentially...")

    # Sort files by modification time so order of dropping is respected
    files_with_mtime = [
        (os.path.join(folder_path, f), os.path.getmtime(os.path.join(folder_path, f)), f)
        for f in files
    ]
    files_with_mtime.sort(key=lambda x: (x[1], x[2]))

    temp_renames = []
    renamed_names = []
    for idx, (f_path, _, orig_name) in enumerate(files_with_mtime, start=1):
        ext = os.path.splitext(orig_name)[1]
        target_name = f"{idx}{ext}"
        if orig_name != target_name:
            temp_path = os.path.join(folder_path, f"__af_temp_{idx}_{orig_name}")
            try:
                os.rename(f_path, temp_path)
                temp_renames.append((temp_path, os.path.join(folder_path, target_name), orig_name, target_name))
            except Exception as e:
                log(f"[RENAME DROPZONE] Error staging temp rename for {orig_name}: {e}")

    for temp_p, final_p, orig_n, target_n in temp_renames:
        try:
            os.rename(temp_p, final_p)
            renamed_names.append(f"{orig_n} -> {target_n}")
            log(f"[RENAME DROPZONE] Renamed '{orig_n}' -> '{target_n}'")
        except Exception as e:
            log(f"[RENAME DROPZONE] Error finalizing rename: {e}")

    if renamed_names:
        notify_macos(
            "AutoFlow Auto-Renamer",
            f"Renamed {len(renamed_names)} dropped file(s) into 1, 2, 3 sequence",
            sound="Glass"
        )


def process_rename_dropzones():
    # 1. Standard predefined dropzones
    process_rename_folder(RENAME_DROPZONE)
    process_rename_folder(RENAME_FILES_DROPZONE)

    # 2. Dynamic dropzones: Any desktop folder that has .autoflow_rules.json with sequential_rename
    try:
        for entry in os.listdir(DESKTOP_DIR):
            entry_path = os.path.join(DESKTOP_DIR, entry)
            if os.path.isdir(entry_path):
                rule_file = os.path.join(entry_path, ".autoflow_rules.json")
                if os.path.exists(rule_file):
                    try:
                        with open(rule_file, "r") as rf:
                            data = json.load(rf)
                            if data.get("rule") == "sequential_rename":
                                process_rename_folder(entry_path)
                    except Exception:
                        pass
    except Exception:
        pass


# =============================================================================
# MAIN EVENT LOOP & DAEMON CONTROLLER
# =============================================================================
def run_all_checks():
    process_email_dropzone()
    process_organizer_dropzone()
    process_react_dropzone()
    process_pdf_dropzone()
    process_docx_dropzones()
    process_rename_dropzones()


def watch_loop(interval: float = 1.0):
    log("AutoFlow Desktop Automation Suite is running.")
    log(f"  [1] Email Dropzone:     {EMAIL_DROPZONE} -> {TARGET_EMAIL}")
    log(f"  [2] Smart Organizer:    {ORGANIZER_DROPZONE}")
    log(f"  [3] React Scaffolder:   {REACT_DROPZONE}")
    log(f"  [4] PDF Dropzone:       {PDF_DROPZONE}")
    log(f"  [4b] DOCX Dropzone:     {DOCS_CONVERSION_DROPZONE}")
    log(f"  [5] Rename Dropzone:    {RENAME_FILES_DROPZONE}")
    notify_macos("AutoFlow Desktop Suite", "All 6 Desktop Automation Dropzones Active!", sound="Hero")

    try:
        while True:
            run_all_checks()
            time.sleep(interval)
    except KeyboardInterrupt:
        log("Automation suite stopped.")


def start_daemon():
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, "r") as f:
                pid = int(f.read().strip())
            os.kill(pid, 0)
            print(f"AutoFlow Desktop Suite daemon already running (PID: {pid}).")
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

    print(f"✓ Started AutoFlow Desktop Automation Suite (PID: {proc.pid})")
    print(f"Monitoring 4 folders on: {DESKTOP_DIR}")
    print(f"Logs: {LOG_FILE}")


def stop_daemon():
    if not os.path.exists(PID_FILE):
        print("No active daemon found.")
        return

    try:
        with open(PID_FILE, "r") as f:
            pid = int(f.read().strip())
        import signal
        os.kill(pid, signal.SIGTERM)
        time.sleep(0.5)
        print(f"✓ Stopped AutoFlow Desktop Suite daemon (PID: {pid}).")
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
            print(f"● AutoFlow Desktop Automation Suite is RUNNING (PID: {pid})")
            print(f"  [1] Email Dropzone:  {EMAIL_DROPZONE} -> {TARGET_EMAIL}")
            print(f"  [2] Smart Organizer: {ORGANIZER_DROPZONE}")
            print(f"  [3] React Projects:  {REACT_DROPZONE}")
            print(f"  [4] PDF Dropzone:    {PDF_DROPZONE}")
            print(f"  Log File: {LOG_FILE}")
            return
        except OSError:
            pass
    print("○ AutoFlow Desktop Automation Suite is STOPPED.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AutoFlow Desktop Automation Suite")
    parser.add_argument("--watch", action="store_true", help="Run watcher in foreground")
    parser.add_argument("--once", action="store_true", help="Run a single pass and exit")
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
        run_all_checks()
    else:
        watch_loop()
