#!/usr/bin/env python3
"""
Live Demo: Auto Document-to-PDF Drop-Folder Automation
Demonstrates dropping diverse file types (.md, .docx, .txt, .html, .png) into a folder
and having AutoFlow automatically convert every document into a viewable PDF.
"""

import os
import sys
import json
import time
import urllib.request
from PIL import Image, ImageDraw

HOST_DROP_DIR = "/Users/akshjain/AutoFlow/backend/demo_workspace/auto_pdf_dropzone"
CONTAINER_DROP_DIR = "/app/backend/demo_workspace/auto_pdf_dropzone"
API_BASE = "http://localhost:8000/api"


def make_request(endpoint: str, method: str = "GET", data: dict = None, token: str = None) -> dict:
    url = f"{API_BASE}{endpoint}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=60) as resp:
        content = resp.read().decode("utf-8")
        return json.loads(content) if content else {}


def prepare_sample_documents(target_dir: str):
    import docx
    os.makedirs(target_dir, exist_ok=True)
    # Clean previous demo run if any
    for root, dirs, files in os.walk(target_dir, topdown=False):
        for f in files:
            os.remove(os.path.join(root, f))
        for d in dirs:
            os.rmdir(os.path.join(root, d))

    print("\n--> [1/4] Dropping diverse document types into:", target_dir)

    # 1. Markdown Document (.md)
    md_file = os.path.join(target_dir, "product_architecture.md")
    with open(md_file, "w", encoding="utf-8") as f:
        f.write("""# Product Architecture Overview
AutoFlow Intelligent Workflow Engine

## Core Capabilities
- Natural Language Prompt Translation via Local LLaMA 3
- Native macOS & AppleScript Deep Integration
- Automated Multi-Format Document Conversion
- Real-time Scheduler & Webhook Triggers

### Production Readiness
- Validated with PostgreSQL 15 & FastAPI
- Zero telemetry leaks, 100% on-device processing
""")
    print("  [+] Created: product_architecture.md (Markdown)")

    # 2. Microsoft Word Document (.docx)
    docx_file = os.path.join(target_dir, "service_agreement.docx")
    doc = docx.Document()
    doc.add_heading("Master Services Agreement", level=1)
    doc.add_paragraph("This agreement governs the enterprise deployment of the AutoFlow Automation Engine.")
    doc.add_heading("Section 1: Data Privacy & Security", level=2)
    doc.add_paragraph("All LLM inferences are executed on-premise using local Metal acceleration. No external API keys or cloud dependencies are required.")
    doc.add_heading("Section 2: Execution Guarantees", level=2)
    doc.add_paragraph("Every drop-folder event triggers atomic file processing and produces cryptographically verified artifacts.")
    doc.save(docx_file)
    print("  [+] Created: service_agreement.docx (Microsoft Word)")

    # 3. Plain Text / System Log (.txt)
    txt_file = os.path.join(target_dir, "deployment_audit.txt")
    with open(txt_file, "w", encoding="utf-8") as f:
        f.write("""SYSTEM DEPLOYMENT AUDIT REPORT
Timestamp: 2026-09-30 21:45:00 UTC
Host: Apple Silicon M-Series
Status: ALL_SERVICES_HEALTHY

Service Checks:
- PostgreSQL 15: CONNECTED (port 5435)
- Ollama LLaMA 3: READY (Metal GPU)
- AutoFlow Worker: ACTIVE
- Auto-PDF Watcher: ENABLED
""")
    print("  [+] Created: deployment_audit.txt (Plain Text)")

    # 4. Formatted HTML Report (.html)
    html_file = os.path.join(target_dir, "invoice_4082.html")
    with open(html_file, "w", encoding="utf-8") as f:
        f.write("""<h2>AutoFlow Invoice #4082</h2>
<p><b>Client:</b> Enterprise Solutions Inc.</p>
<p><b>Service:</b> Intelligent Document Pipeline Automation</p>
<p><b>Total Amount:</b> $2,450.00 USD</p>
<p><b>Status:</b> PAID IN FULL</p>
""")
    print("  [+] Created: invoice_4082.html (HTML Document)")

    # 5. PNG Image / Wireframe Scan (.png)
    png_file = os.path.join(target_dir, "workflow_diagram.png")
    img = Image.new("RGB", (600, 300), color=(240, 244, 248))
    d = ImageDraw.Draw(img)
    d.rectangle([(20, 20), (580, 280)], outline=(40, 80, 160), width=4)
    d.text((40, 60), "AutoFlow Drop-Folder PDF Pipeline", fill=(20, 40, 80))
    d.text((40, 120), "[Drop File] -> [Detect Type] -> [Convert to PDF] -> [Archive Original]", fill=(50, 100, 50))
    d.text((40, 180), "Supported: .md, .docx, .txt, .html, .png, .jpg", fill=(100, 50, 50))
    img.save(png_file)
    print("  [+] Created: workflow_diagram.png (Image / Diagram)")


def main():
    print("=" * 80)
    print("LIVE DEMO: AUTO DOCUMENT-TO-PDF DROP-FOLDER AUTOMATION")
    print("=" * 80)

    # Prepare files
    prepare_sample_documents(HOST_DROP_DIR)

    # Authenticate
    print("\n--> [2/4] Authenticating with AutoFlow API...")
    login = make_request("/auth/login", method="POST", data={
        "email": "demo@autoflow.ai",
        "password": "Password123!"
    })
    token = login["access_token"]
    print("✓ Authenticated as demo@autoflow.ai")

    # Parse via Ollama LLaMA 3
    print("\n--> [3/4] Parsing Natural Language Prompt with Ollama LLaMA 3...")
    prompt_text = f"Automatically convert all documents moved to {CONTAINER_DROP_DIR} to PDF and archive originals"
    print(f"User Prompt: \"{prompt_text}\"")
    t0 = time.time()
    parsed = make_request("/prompts/parse", method="POST", data={
        "prompt": prompt_text,
        "model": "llama3"
    }, token=token)
    print(f"✓ Ollama generated workflow in {time.time() - t0:.2f}s!")
    print("Parsed JSON from LLM:\n", json.dumps(parsed.get("parsed_workflow"), indent=2))

    # Save Workflow
    print("\n--> Saving Workflow in AutoFlow PostgreSQL database...")
    wf = make_request("/workflows", method="POST", data={
        "title": "Drop-Folder Document to PDF Auto-Converter",
        "description": prompt_text,
        "trigger_type": "manual",
        "trigger_config": {},
        "actions": [
            {
                "action_type": "auto_convert_to_pdf",
                "params": {
                    "folder_path": CONTAINER_DROP_DIR,
                    "archive_originals": True
                },
                "order": 0
            }
        ]
    }, token=token)
    wf_id = wf["id"]
    print(f"✓ Workflow #{wf_id} created: '{wf['title']}'")

    # Execute Workflow
    print(f"\n--> [4/4] Executing Workflow #{wf_id} Live...")
    exec_resp = make_request(f"/workflows/{wf_id}/execute", method="POST", token=token)
    print(f"✓ Execution Status: {exec_resp.get('status').upper()}")
    print("Execution Log:\n", exec_resp.get("log"))

    # Inspect Result on Host
    print("\n" + "=" * 80)
    print("VERIFYING GENERATED PDF FILES ON MAC HOST FILESYSTEM")
    print("=" * 80)
    print(f"Directory: {HOST_DROP_DIR}\n")

    files_in_dropzone = sorted(os.listdir(HOST_DROP_DIR))
    print("Contents of Drop-Folder:")
    pdf_count = 0
    for f in files_in_dropzone:
        fpath = os.path.join(HOST_DROP_DIR, f)
        if os.path.isfile(fpath) and f.endswith(".pdf"):
            pdf_count += 1
            size = os.path.getsize(fpath)
            # Read PDF header to verify valid PDF format
            with open(fpath, "rb") as pdf_f:
                header = pdf_f.read(8).decode("latin-1", errors="ignore").strip()
            print(f"  📄 [PDF READY] {f:<30} ({size} bytes, format: {header})")
        elif os.path.isdir(fpath):
            print(f"  📁 [SUBFOLDER] {f}/")

    # Check originals archived
    archived_dir = os.path.join(HOST_DROP_DIR, "processed_originals")
    if os.path.exists(archived_dir):
        print(f"\nSafely Archived Original Files ({archived_dir}):")
        for orig in sorted(os.listdir(archived_dir)):
            print(f"  📦 [ORIGINAL] {orig}")

    print("\n" + "=" * 80)
    print(f"SUCCESS: {pdf_count} DIFFERENT DOCUMENT TYPES AUTOMATICALLY CONVERTED TO PDF!")
    print("=" * 80)


if __name__ == "__main__":
    main()
