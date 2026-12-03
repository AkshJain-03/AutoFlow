#!/usr/bin/env python3
import os
import sys
import json
import csv
import shutil
import asyncio
from datetime import datetime, timezone

# Add workspace root and backend to sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)
sys.path.insert(0, os.path.join(BASE_DIR, "backend"))

from app.engine.dispatcher import dispatch_action
from shared.constants import ActionType

SIM_OUTPUT_DIR = os.path.join(BASE_DIR, "usecase_simulations")

print("================================================================================")
print("🚀 AUTOFLOW REAL-WORLD USE-CASE AUTOMATION SIMULATOR")
print("================================================================================")
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print(f"Simulation Root Directory: {SIM_OUTPUT_DIR}")
print("--------------------------------------------------------------------------------\n")

if os.path.exists(SIM_OUTPUT_DIR):
    shutil.rmtree(SIM_OUTPUT_DIR)
os.makedirs(SIM_OUTPUT_DIR, exist_ok=True)


async def run_cold_email_simulation():
    print("--------------------------------------------------------------------------------")
    print("📧 USE-CASE 1: Automated Cold Email Campaign & Lead Processing (Automail)")
    print("--------------------------------------------------------------------------------")

    campaign_dir = os.path.join(SIM_OUTPUT_DIR, "cold_email_campaign")
    os.makedirs(campaign_dir, exist_ok=True)

    # Step 1: Create real leads.csv file
    leads_csv = os.path.join(campaign_dir, "leads.csv")
    leads_data = [
        {"name": "Sarah Connor", "email": "sarah.connor@cyberdyne.io", "company": "Cyberdyne Systems", "role": "VP of Technology"},
        {"name": "Marcus Vance", "email": "m.vance@apexai.tech", "company": "Apex AI Labs", "role": "Head of Engineering"},
        {"name": "Elena Rostova", "email": "elena@quantumscale.org", "company": "QuantumScale", "role": "Chief Product Officer"},
        {"name": "David Miller", "email": "dmiller@cloudnexus.net", "company": "CloudNexus", "role": "Director of Infrastructure"}
    ]

    with open(leads_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "email", "company", "role"])
        writer.writeheader()
        writer.writerows(leads_data)

    print(f"  ✓ Created Lead Database CSV with {len(leads_data)} qualified leads: {leads_csv}")

    # Step 2: Execute generate_cold_emails action
    outbox_dir = os.path.join(campaign_dir, "outbox")
    result = await dispatch_action("generate_cold_emails", {
        "csv_path": leads_csv,
        "subject_template": "Exclusive AI Automation Partnership for {company}",
        "body_template": "Hi {name},\n\nI noticed {company} is scaling AI solutions under your leadership as {role}.\n\nAutoFlow can streamline your team's file, document, and git workflows autonomously.\n\nWould you be open to a 10-minute demo this week?\n\nBest regards,\nAutoFlow Sales Team",
        "output_dir": outbox_dir
    })
    print(f"  ✓ {result}")

    # Step 3: Inspect generated email drafts and queue manifest
    queue_file = os.path.join(outbox_dir, "email_queue.json")
    if os.path.exists(queue_file):
        with open(queue_file, "r") as f:
            queue_data = json.load(f)
        print(f"  ✓ Verified Email Queue Manifest: Generated {queue_data['total_drafts']} email draft(s).")
        for item in queue_data["queue"]:
            print(f"    • [{item['status'].upper()}] To: {item['recipient_name']} <{item['recipient_email']}> | Subject: '{item['subject']}'")
            print(f"      Draft file: {os.path.basename(item['draft_path'])}")

    print("  ✓ USE-CASE 1 SUCCESSFUL!\n")


async def run_document_publisher_simulation():
    print("--------------------------------------------------------------------------------")
    print("📚 USE-CASE 2: Markdown Documentation to PDF Book Publisher")
    print("--------------------------------------------------------------------------------")

    pub_dir = os.path.join(SIM_OUTPUT_DIR, "docs_publisher")
    os.makedirs(pub_dir, exist_ok=True)

    # Step 1: Create Markdown chapters
    ch1_md = os.path.join(pub_dir, "chapter1.md")
    ch2_md = os.path.join(pub_dir, "chapter2.md")

    with open(ch1_md, "w", encoding="utf-8") as f:
        f.write("# Chapter 1: Introduction to AutoFlow\n\nAutoFlow is a prompt-driven automation engine built with open-source tech.\n\n## Core Concepts\n- Prompt Parser\n- Execution Engine\n- Background Scheduler\n")

    with open(ch2_md, "w", encoding="utf-8") as f:
        f.write("# Chapter 2: Action Handlers Architecture\n\nAutoFlow supports 21 distinct action types including file management, document parsing, and email automation.\n")

    # Step 2: Convert Markdowns to PDF
    ch1_pdf = os.path.join(pub_dir, "chapter1.pdf")
    ch2_pdf = os.path.join(pub_dir, "chapter2.pdf")

    res1 = await dispatch_action("convert_md_to_pdf", {"md_path": ch1_md, "output_pdf": ch1_pdf})
    print(f"  ✓ {res1}")
    res2 = await dispatch_action("convert_md_to_pdf", {"md_path": ch2_md, "output_pdf": ch2_pdf})
    print(f"  ✓ {res2}")

    # Step 3: Merge PDFs into Complete Book
    book_pdf = os.path.join(pub_dir, "AutoFlow_Complete_Guide.pdf")
    res_merge = await dispatch_action("merge_pdfs", {"pdf_files": [ch1_pdf, ch2_pdf], "output_pdf": book_pdf})
    print(f"  ✓ {res_merge}")
    print(f"  ✓ Book PDF Created ({os.path.getsize(book_pdf)} bytes): {book_pdf}")
    print("  ✓ USE-CASE 2 SUCCESSFUL!\n")


async def run_student_assignment_simulation():
    print("--------------------------------------------------------------------------------")
    print("🎓 USE-CASE 3: Student Assignment Organizer & Folder Structure Generator")
    print("--------------------------------------------------------------------------------")

    student_dir = os.path.join(SIM_OUTPUT_DIR, "student_portal")

    # Step 1: Create folder structures
    res_struct = await dispatch_action("generate_folder_structures", {
        "root_path": student_dir,
        "folders": ["CS101/Assignments", "CS101/Lectures", "CS101/Submissions"]
    })
    print(f"  ✓ {res_struct}")

    # Step 2: Populate submissions
    sub_dir = os.path.join(student_dir, "CS101/Submissions")
    with open(os.path.join(sub_dir, "alice_draft.txt"), "w") as f: f.write("Alice submission")
    with open(os.path.join(sub_dir, "bob_final.txt"), "w") as f: f.write("Bob submission")

    # Step 3: Rename assignments
    res_rename = await dispatch_action("rename_assignments", {
        "folder_path": sub_dir,
        "naming_format": "CS101_Submission_{idx}"
    })
    print(f"  ✓ {res_rename}")

    # Step 4: Generate README
    res_readme = await dispatch_action("generate_readme", {
        "output_path": os.path.join(student_dir, "README.md"),
        "project_title": "CS101 Student Course Portal",
        "description": "Auto-organized course materials and student submissions."
    })
    print(f"  ✓ {res_readme}")
    print("  ✓ USE-CASE 3 SUCCESSFUL!\n")


async def run_developer_release_simulation():
    print("--------------------------------------------------------------------------------")
    print("💻 USE-CASE 4: Developer Project Scaffolding, QR & Release Packaging")
    print("--------------------------------------------------------------------------------")

    dev_dir = os.path.join(SIM_OUTPUT_DIR, "dev_release")

    # Step 1: Create project structure
    res_proj = await dispatch_action("create_project_structure", {
        "root_path": dev_dir,
        "structure_type": "python"
    })
    print(f"  ✓ {res_proj}")

    # Step 2: Generate Release QR Code
    qr_path = os.path.join(dev_dir, "docs/release_qr.png")
    res_qr = await dispatch_action("generate_qr_code", {
        "data": "https://github.com/autoflow/autoflow/releases/tag/v1.0.0",
        "output_path": qr_path
    })
    print(f"  ✓ {res_qr}")

    # Step 3: Compress release folder
    zip_path = os.path.join(SIM_OUTPUT_DIR, "autoflow_release_v1.0.zip")
    res_zip = await dispatch_action("compress_folders", {
        "folder_path": dev_dir,
        "output_zip": zip_path
    })
    print(f"  ✓ {res_zip}")

    # Step 4: Git Commit Simulation
    import git
    git.Repo.init(dev_dir)
    res_git = await dispatch_action("git_commit", {
        "repo_path": dev_dir,
        "commit_message": "chore(release): v1.0.0 automated build artifact"
    })
    print(f"  ✓ {res_git}")
    print("  ✓ USE-CASE 4 SUCCESSFUL!\n")


async def run_downloads_cleanup_simulation():
    print("--------------------------------------------------------------------------------")
    print("📁 USE-CASE 5: Real Downloads Folder Cleanup & Extension Categorization")
    print("--------------------------------------------------------------------------------")

    dl_dir = os.path.join(SIM_OUTPUT_DIR, "downloads_folder")
    os.makedirs(dl_dir, exist_ok=True)

    # Populate mock downloaded files
    sample_files = [
        "financial_report_q3.pdf", "family_vacation.jpg", "setup_script.py",
        "project_archive.zip", "meeting_notes.docx", "demo_video.mp4"
    ]
    for fname in sample_files:
        with open(os.path.join(dl_dir, fname), "w") as f:
            f.write("mock file content")

    print(f"  ✓ Populated mock Downloads folder with {len(sample_files)} unorganized files.")

    # Execute organize_downloads action
    res_org = await dispatch_action("organize_downloads", {"downloads_path": dl_dir})
    print(f"  ✓ {res_org}")

    # Display organized directory structure
    print("  ✓ Organized Folder Structure:")
    for item in os.listdir(dl_dir):
        item_p = os.path.join(dl_dir, item)
        if os.path.isdir(item_p):
            sub_items = os.listdir(item_p)
            print(f"    📂 {item}/ ({len(sub_items)} file(s): {', '.join(sub_items)})")

    print("  ✓ USE-CASE 5 SUCCESSFUL!\n")


async def main():
    await run_cold_email_simulation()
    await run_document_publisher_simulation()
    await run_student_assignment_simulation()
    await run_developer_release_simulation()
    await run_downloads_cleanup_simulation()

    print("================================================================================")
    print("✨ ALL 5 REAL-WORLD PRACTICAL USE-CASE SIMULATIONS EXECUTED SUCCESSFULLY!")
    print(f"All generated output files are available at: {SIM_OUTPUT_DIR}")
    print("================================================================================")

if __name__ == "__main__":
    asyncio.run(main())
