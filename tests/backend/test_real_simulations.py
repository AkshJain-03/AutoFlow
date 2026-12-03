"""
AutoFlow — Real-World Use-Case Simulation Tests
================================================
These tests simulate ACTUAL end-to-end use-cases by:
  1. Registering a user and obtaining a JWT token
  2. Creating a workflow via POST /api/workflows with real action params
  3. Executing it via POST /api/workflows/{id}/execute
  4. Verifying REAL file-system artifacts (folders, files, .eml drafts, reports, etc.)
  5. Checking execution logs, analytics, and history

Every test uses an isolated temp directory that is cleaned up after.
"""

import os
import json
import shutil
import tempfile
import pytest
import pytest_asyncio
from httpx import AsyncClient


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def register_and_login(client: AsyncClient, email: str = "simuser@autoflow.io", name: str = "Sim User"):
    """Register a new user and return Authorization headers."""
    await client.post("/api/auth/register", json={
        "email": email,
        "name": name,
        "password": "StrongPass123!"
    })
    login_resp = await client.post("/api/auth/login", json={
        "email": email,
        "password": "StrongPass123!"
    })
    token = login_resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def create_and_execute_workflow(client, headers, title, description, trigger_type, actions):
    """Create a workflow and execute it. Returns (workflow_resp, execution_resp)."""
    wf_resp = await client.post("/api/workflows", json={
        "title": title,
        "description": description,
        "trigger_type": trigger_type,
        "actions": actions
    }, headers=headers)
    assert wf_resp.status_code == 201, f"Workflow creation failed: {wf_resp.text}"
    wf_data = wf_resp.json()

    exec_resp = await client.post(f"/api/workflows/{wf_data['id']}/execute", headers=headers)
    assert exec_resp.status_code == 200, f"Workflow execution failed: {exec_resp.text}"
    exec_data = exec_resp.json()

    return wf_data, exec_data


# ===========================================================================
# SIMULATION 1: Cold Email Campaign (CSV → .eml drafts + queue manifest)
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_cold_email_campaign(client: AsyncClient, tmp_path):
    """
    Use-case: A sales team uploads a CSV of leads, AutoFlow generates
    personalized cold email drafts (.eml) and an email_queue.json manifest.
    """
    headers = await register_and_login(client, "sales@autoflow.io", "Sales Bot")

    # Prepare a leads CSV
    csv_path = str(tmp_path / "leads.csv")
    with open(csv_path, "w") as f:
        f.write("name,email,company,role\n")
        f.write("Alice Smith,alice@techcorp.io,TechCorp,CTO\n")
        f.write("Bob Jones,bob@innovate.co,InnovateCo,VP Product\n")
        f.write("Carol Vance,carol@growthlabs.org,GrowthLabs,Ops Lead\n")

    output_dir = str(tmp_path / "email_campaign_output")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Cold Email Outreach",
        description="Generate cold emails from leads CSV",
        trigger_type="manual",
        actions=[
            {
                "action_type": "generate_cold_emails",
                "order": 0,
                "params": {
                    "csv_path": csv_path,
                    "subject_template": "Partnership Opportunity for {company}",
                    "body_template": "Hi {name},\n\nI saw your role as {role} at {company}. Let's connect!\n\nBest,\nAutoFlow",
                    "output_dir": output_dir
                }
            }
        ]
    )

    # Verify execution succeeded
    assert exec_data["status"] == "success", f"Execution failed: {exec_data.get('error_message')}"
    assert "3 lead(s)" in exec_data["log"]

    # Verify actual files on disk
    assert os.path.isdir(output_dir), "Output directory was not created"
    eml_files = [f for f in os.listdir(output_dir) if f.endswith(".eml")]
    assert len(eml_files) == 3, f"Expected 3 .eml files, got {len(eml_files)}"

    queue_file = os.path.join(output_dir, "email_queue.json")
    assert os.path.exists(queue_file), "email_queue.json was not created"

    with open(queue_file) as f:
        queue_data = json.load(f)
    assert queue_data["total_drafts"] == 3
    assert len(queue_data["queue"]) == 3
    assert queue_data["queue"][0]["recipient_name"] == "Alice Smith"
    assert queue_data["queue"][1]["recipient_email"] == "bob@innovate.co"

    # Verify .eml content
    first_eml = os.path.join(output_dir, eml_files[0])
    with open(first_eml) as f:
        eml_content = f.read()
    assert "Partnership Opportunity" in eml_content
    assert "autoflow.org" in eml_content


# ===========================================================================
# SIMULATION 2: Single Email Draft Generation
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_send_email_draft(client: AsyncClient, tmp_path):
    """
    Use-case: A user sends a single automated email (in draft mode).
    AutoFlow generates .eml and .txt draft files.
    """
    headers = await register_and_login(client, "notify@autoflow.io", "Notify Bot")

    outbox = str(tmp_path / "outbox")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Welcome Email Draft",
        description="Send a welcome email to a new team member",
        trigger_type="manual",
        actions=[
            {
                "action_type": "send_email",
                "order": 0,
                "params": {
                    "recipient": "newhire@company.io",
                    "subject": "Welcome to the Team!",
                    "body": "Hi there!\n\nWelcome aboard. We're excited to have you.\n\nBest,\nHR Team",
                    "mode": "draft",
                    "output_dir": outbox
                }
            }
        ]
    )

    assert exec_data["status"] == "success"
    assert os.path.isdir(outbox)

    eml_files = [f for f in os.listdir(outbox) if f.endswith(".eml")]
    txt_files = [f for f in os.listdir(outbox) if f.endswith(".txt")]
    assert len(eml_files) == 1, f"Expected 1 .eml, got {len(eml_files)}"
    assert len(txt_files) == 1, f"Expected 1 .txt, got {len(txt_files)}"

    with open(os.path.join(outbox, txt_files[0])) as f:
        content = f.read()
    assert "newhire@company.io" in content
    assert "Welcome to the Team!" in content


# ===========================================================================
# SIMULATION 3: Create Project Structure (Python Scaffold)
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_create_python_project(client: AsyncClient, tmp_path):
    """
    Use-case: A developer scaffolds a new Python project with standard
    directories (src, tests, docs) and a README.md.
    """
    headers = await register_and_login(client, "dev@autoflow.io", "Dev Bot")
    project_root = str(tmp_path / "my_python_project")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Python Project Scaffold",
        description="Create a standard Python project structure",
        trigger_type="manual",
        actions=[
            {
                "action_type": "create_project_structure",
                "order": 0,
                "params": {
                    "root_path": project_root,
                    "structure_type": "python"
                }
            }
        ]
    )

    assert exec_data["status"] == "success"
    assert os.path.isdir(project_root)
    assert os.path.isdir(os.path.join(project_root, "src"))
    assert os.path.isdir(os.path.join(project_root, "tests"))
    assert os.path.isdir(os.path.join(project_root, "docs"))
    assert os.path.exists(os.path.join(project_root, "README.md"))


# ===========================================================================
# SIMULATION 4: Organize Downloads Folder
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_organize_downloads(client: AsyncClient, tmp_path):
    """
    Use-case: A user points AutoFlow at their Downloads folder.
    AutoFlow auto-categorizes files into Images/, Documents/, Code/, etc.
    """
    headers = await register_and_login(client, "cleanup@autoflow.io", "Cleanup Bot")

    downloads = str(tmp_path / "Downloads")
    os.makedirs(downloads)

    # Create sample files of various types
    test_files = {
        "photo.png": b"fake-png-data",
        "report.pdf": b"fake-pdf-data",
        "notes.txt": b"some notes",
        "app.py": b"print('hello')",
        "styles.css": b"body { color: red; }",
        "data.json": b'{"key": "value"}',
        "video.mp4": b"fake-video",
        "archive.zip": b"fake-zip",
        "image.jpg": b"fake-jpg",
        "document.docx": b"fake-docx",
    }
    for fname, content in test_files.items():
        with open(os.path.join(downloads, fname), "wb") as f:
            f.write(content)

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Organize Downloads",
        description="Auto-categorize files in Downloads",
        trigger_type="manual",
        actions=[
            {
                "action_type": "organize_downloads",
                "order": 0,
                "params": {"downloads_path": downloads}
            }
        ]
    )

    assert exec_data["status"] == "success"
    assert "10 file(s)" in exec_data["log"]

    # Verify categorized subfolders
    assert os.path.exists(os.path.join(downloads, "Images", "photo.png"))
    assert os.path.exists(os.path.join(downloads, "Images", "image.jpg"))
    assert os.path.exists(os.path.join(downloads, "Documents", "report.pdf"))
    assert os.path.exists(os.path.join(downloads, "Documents", "notes.txt"))
    assert os.path.exists(os.path.join(downloads, "Documents", "document.docx"))
    assert os.path.exists(os.path.join(downloads, "Code", "app.py"))
    assert os.path.exists(os.path.join(downloads, "Code", "styles.css"))
    assert os.path.exists(os.path.join(downloads, "Code", "data.json"))
    assert os.path.exists(os.path.join(downloads, "Videos", "video.mp4"))
    assert os.path.exists(os.path.join(downloads, "Archives", "archive.zip"))


# ===========================================================================
# SIMULATION 5: Multi-Step Workflow — Folder + Report + Backup
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_multistep_folder_report_backup(client: AsyncClient, tmp_path):
    """
    Use-case: A project manager creates a project folder structure,
    generates a status report inside it, then backs up the whole thing.
    """
    headers = await register_and_login(client, "pm@autoflow.io", "PM Bot")

    project_dir = str(tmp_path / "project_alpha")
    report_path = os.path.join(project_dir, "STATUS_REPORT.txt")
    backup_dest = str(tmp_path / "backups")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Project Setup + Report + Backup",
        description="Full project lifecycle: create → report → backup",
        trigger_type="manual",
        actions=[
            {
                "action_type": "create_folders",
                "order": 0,
                "params": {"folder_paths": [project_dir]}
            },
            {
                "action_type": "generate_reports",
                "order": 1,
                "params": {
                    "report_type": "project_status",
                    "output_path": report_path
                }
            },
            {
                "action_type": "backup_folders",
                "order": 2,
                "params": {
                    "source_folder": project_dir,
                    "backup_destination": backup_dest
                }
            }
        ]
    )

    assert exec_data["status"] == "success"

    # Step 1: Folder exists
    assert os.path.isdir(project_dir)

    # Step 2: Report was generated
    assert os.path.exists(report_path)
    with open(report_path) as f:
        report_text = f.read()
    assert "PROJECT_STATUS" in report_text.upper()

    # Step 3: Backup folder was created
    assert os.path.isdir(backup_dest)
    backup_dirs = os.listdir(backup_dest)
    assert len(backup_dirs) == 1
    assert backup_dirs[0].startswith("backup_")

    # Verify backup contains the report
    backup_report = os.path.join(backup_dest, backup_dirs[0], "STATUS_REPORT.txt")
    assert os.path.exists(backup_report)


# ===========================================================================
# SIMULATION 6: Generate Folder Structures (Student Weekly Folders)
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_student_weekly_folders(client: AsyncClient, tmp_path):
    """
    Use-case: A student creates organized weekly assignment folders
    with subfolders for each subject.
    """
    headers = await register_and_login(client, "student@autoflow.io", "Student Bot")

    root = str(tmp_path / "semester_6")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Weekly Assignment Folders",
        description="Create weekly folders for semester assignments",
        trigger_type="manual",
        actions=[
            {
                "action_type": "generate_folder_structures",
                "order": 0,
                "params": {
                    "root_path": root,
                    "folders": [
                        "Week1/Math", "Week1/Physics", "Week1/CS",
                        "Week2/Math", "Week2/Physics", "Week2/CS",
                        "Week3/Math", "Week3/Physics", "Week3/CS",
                        "Week4/Math", "Week4/Physics", "Week4/CS"
                    ]
                }
            }
        ]
    )

    assert exec_data["status"] == "success"
    assert "12 subfolder(s)" in exec_data["log"]

    for week in ["Week1", "Week2", "Week3", "Week4"]:
        for subject in ["Math", "Physics", "CS"]:
            assert os.path.isdir(os.path.join(root, week, subject)), \
                f"Missing folder: {week}/{subject}"


# ===========================================================================
# SIMULATION 7: Compress Folder + Extract ZIP
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_compress_and_extract(client: AsyncClient, tmp_path):
    """
    Use-case: A developer compresses a release folder, then extracts it
    to verify the archive is valid.
    """
    headers = await register_and_login(client, "devops@autoflow.io", "DevOps Bot")

    # Create source with files
    source_dir = str(tmp_path / "release_v1")
    os.makedirs(source_dir)
    for fname in ["app.js", "style.css", "index.html"]:
        with open(os.path.join(source_dir, fname), "w") as f:
            f.write(f"// {fname} content")

    zip_path = str(tmp_path / "release_v1.zip")
    extract_dir = str(tmp_path / "release_extracted")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Compress + Extract Release",
        description="Zip release folder and verify by extracting",
        trigger_type="manual",
        actions=[
            {
                "action_type": "compress_folders",
                "order": 0,
                "params": {
                    "folder_path": source_dir,
                    "output_zip": zip_path
                }
            },
            {
                "action_type": "extract_zip",
                "order": 1,
                "params": {
                    "zip_path": zip_path,
                    "destination_folder": extract_dir
                }
            }
        ]
    )

    assert exec_data["status"] == "success"
    assert os.path.exists(zip_path)
    assert os.path.isdir(extract_dir)

    # Verify extracted files match originals
    extracted_files = os.listdir(extract_dir)
    assert "app.js" in extracted_files
    assert "style.css" in extracted_files
    assert "index.html" in extracted_files


# ===========================================================================
# SIMULATION 8: Copy Files Between Folders
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_copy_files(client: AsyncClient, tmp_path):
    """
    Use-case: Copy all assets from a staging folder to a production folder.
    """
    headers = await register_and_login(client, "ops@autoflow.io", "Ops Bot")

    src = str(tmp_path / "staging")
    dest = str(tmp_path / "production")
    os.makedirs(src)

    for i in range(5):
        with open(os.path.join(src, f"asset_{i}.txt"), "w") as f:
            f.write(f"Asset #{i}")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Deploy Assets to Production",
        description="Copy staging assets to production folder",
        trigger_type="manual",
        actions=[
            {
                "action_type": "copy_files",
                "order": 0,
                "params": {
                    "source_folder": src,
                    "destination_folder": dest,
                    "pattern": "*.txt"
                }
            }
        ]
    )

    assert exec_data["status"] == "success"
    assert "5 file(s)" in exec_data["log"]
    assert os.path.isdir(dest)

    for i in range(5):
        assert os.path.exists(os.path.join(dest, f"asset_{i}.txt"))
        # Source files should STILL exist (copy, not move)
        assert os.path.exists(os.path.join(src, f"asset_{i}.txt"))


# ===========================================================================
# SIMULATION 9: Move Files Between Folders
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_move_files(client: AsyncClient, tmp_path):
    """
    Use-case: Move processed invoices from inbox to archive.
    """
    headers = await register_and_login(client, "accounting@autoflow.io", "Accounting Bot")

    inbox = str(tmp_path / "inbox")
    archive = str(tmp_path / "archive")
    os.makedirs(inbox)

    for i in range(3):
        with open(os.path.join(inbox, f"invoice_{i}.pdf"), "w") as f:
            f.write(f"Invoice #{i}")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Archive Invoices",
        description="Move invoices from inbox to archive",
        trigger_type="manual",
        actions=[
            {
                "action_type": "move_files",
                "order": 0,
                "params": {
                    "source_folder": inbox,
                    "destination_folder": archive,
                    "pattern": "*.pdf"
                }
            }
        ]
    )

    assert exec_data["status"] == "success"
    assert "3 file(s)" in exec_data["log"]

    # Files should be in archive, NOT in inbox
    for i in range(3):
        assert os.path.exists(os.path.join(archive, f"invoice_{i}.pdf"))
        assert not os.path.exists(os.path.join(inbox, f"invoice_{i}.pdf"))


# ===========================================================================
# SIMULATION 10: Generate README
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_generate_readme(client: AsyncClient, tmp_path):
    """
    Use-case: Generate a README.md for a new project.
    """
    headers = await register_and_login(client, "readme@autoflow.io", "Readme Bot")

    readme_path = str(tmp_path / "my_project" / "README.md")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Generate Project README",
        description="Create a README for our new project",
        trigger_type="manual",
        actions=[
            {
                "action_type": "generate_readme",
                "order": 0,
                "params": {
                    "output_path": readme_path,
                    "project_title": "AutoFlow CLI Tool",
                    "description": "A command-line tool for workflow automation."
                }
            }
        ]
    )

    assert exec_data["status"] == "success"
    assert os.path.exists(readme_path)

    with open(readme_path) as f:
        content = f.read()
    assert "# AutoFlow CLI Tool" in content
    assert "workflow automation" in content


# ===========================================================================
# SIMULATION 11: Rename Assignments (Batch Rename)
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_rename_assignments(client: AsyncClient, tmp_path):
    """
    Use-case: A teacher has a folder of student submissions with messy names.
    AutoFlow renames them in a consistent format.
    """
    headers = await register_and_login(client, "teacher@autoflow.io", "Teacher Bot")

    folder = str(tmp_path / "submissions")
    os.makedirs(folder)

    # Create messy-named files
    for name in ["john_final_v2.pdf", "sarah draft 3.pdf", "mike_assignment.pdf"]:
        with open(os.path.join(folder, name), "w") as f:
            f.write(f"Content of {name}")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Rename Student Submissions",
        description="Batch rename assignment files",
        trigger_type="manual",
        actions=[
            {
                "action_type": "rename_assignments",
                "order": 0,
                "params": {
                    "folder_path": folder,
                    "naming_format": "Submission_{idx}"
                }
            }
        ]
    )

    assert exec_data["status"] == "success"
    assert "3 assignment file(s)" in exec_data["log"]

    renamed_files = os.listdir(folder)
    assert len(renamed_files) == 3
    # All files should now start with "Submission_"
    for f in renamed_files:
        assert f.startswith("Submission_"), f"File '{f}' was not renamed correctly"


# ===========================================================================
# SIMULATION 12: Full Pipeline — Cold Email with Follow-Up Verification
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_full_pipeline_email_then_verify_analytics(client: AsyncClient, tmp_path):
    """
    Full pipeline simulation:
      1. Create a cold email campaign workflow
      2. Execute it
      3. Verify execution logs
      4. Check analytics dashboard reflects the execution
      5. List executions and verify history
    """
    headers = await register_and_login(client, "pipeline@autoflow.io", "Pipeline Bot")

    output_dir = str(tmp_path / "pipeline_emails")

    # Step 1 + 2: Create and execute
    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Pipeline Test Campaign",
        description="Full pipeline test",
        trigger_type="manual",
        actions=[
            {
                "action_type": "generate_cold_emails",
                "order": 0,
                "params": {
                    "leads": [
                        {"name": "Test Lead 1", "email": "lead1@test.com", "company": "TestCo", "role": "CEO"},
                        {"name": "Test Lead 2", "email": "lead2@test.com", "company": "DemoCo", "role": "CTO"}
                    ],
                    "output_dir": output_dir
                }
            }
        ]
    )

    assert exec_data["status"] == "success"
    assert exec_data["workflow_id"] == wf_data["id"]

    # Step 3: Check execution log
    assert "2 lead(s)" in exec_data["log"]
    assert "COMPLETED SUCCESSFULLY" in exec_data["log"]

    # Step 4: Check analytics
    analytics_resp = await client.get("/api/analytics/overview", headers=headers)
    assert analytics_resp.status_code == 200
    analytics = analytics_resp.json()

    assert analytics["workflows"]["total"] == 1
    assert analytics["workflows"]["active"] == 1
    assert analytics["executions"]["total"] == 1
    assert analytics["executions"]["success_rate"] == 100.0

    # Step 5: Check execution history
    exec_list_resp = await client.get(f"/api/workflows/{wf_data['id']}/executions", headers=headers)
    assert exec_list_resp.status_code == 200
    exec_list = exec_list_resp.json()
    assert exec_list["total"] >= 1

    # Step 6: Verify files on disk
    eml_files = [f for f in os.listdir(output_dir) if f.endswith(".eml")]
    assert len(eml_files) == 2


# ===========================================================================
# SIMULATION 13: Delete Files Workflow
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_delete_files(client: AsyncClient, tmp_path):
    """
    Use-case: Clean up temporary build artifacts.
    """
    headers = await register_and_login(client, "build@autoflow.io", "Build Bot")

    build_dir = str(tmp_path / "build_output")
    os.makedirs(build_dir)

    # Create temp artifacts
    for i in range(4):
        with open(os.path.join(build_dir, f"artifact_{i}.tmp"), "w") as f:
            f.write(f"temp data {i}")

    # Also create a file we DON'T want to delete
    with open(os.path.join(build_dir, "keep_me.log"), "w") as f:
        f.write("important log")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Clean Build Artifacts",
        description="Delete temp files from build output",
        trigger_type="manual",
        actions=[
            {
                "action_type": "delete_files",
                "order": 0,
                "params": {
                    "folder_path": build_dir,
                    "pattern": "*.tmp"
                }
            }
        ]
    )

    assert exec_data["status"] == "success"
    assert "4 file(s)" in exec_data["log"]

    remaining = os.listdir(build_dir)
    assert len(remaining) == 1
    assert "keep_me.log" in remaining


# ===========================================================================
# SIMULATION 14: Create Node.js Project Structure
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_create_node_project(client: AsyncClient, tmp_path):
    """
    Use-case: Scaffold a Node.js project.
    """
    headers = await register_and_login(client, "node@autoflow.io", "Node Bot")
    project_root = str(tmp_path / "my_node_app")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Node.js Project Scaffold",
        description="Create Node project structure",
        trigger_type="manual",
        actions=[
            {
                "action_type": "create_project_structure",
                "order": 0,
                "params": {
                    "root_path": project_root,
                    "structure_type": "node"
                }
            }
        ]
    )

    assert exec_data["status"] == "success"
    assert os.path.isdir(os.path.join(project_root, "src"))
    assert os.path.isdir(os.path.join(project_root, "public"))
    assert os.path.isdir(os.path.join(project_root, "tests"))
    assert os.path.exists(os.path.join(project_root, "README.md"))


# ===========================================================================
# SIMULATION 15: Multi-User Isolation — Two users create and execute workflows
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_multi_user_isolation(client: AsyncClient, tmp_path):
    """
    Two users create workflows. Each can only see and execute their own.
    """
    headers_a = await register_and_login(client, "alice@autoflow.io", "Alice")
    headers_b = await register_and_login(client, "bob@autoflow.io", "Bob")

    dir_a = str(tmp_path / "alice_project")
    dir_b = str(tmp_path / "bob_project")

    # Alice creates a workflow
    wf_a, exec_a = await create_and_execute_workflow(
        client, headers_a,
        title="Alice's Folders",
        description="Alice creates folders",
        trigger_type="manual",
        actions=[{"action_type": "create_folders", "order": 0, "params": {"folder_paths": [dir_a]}}]
    )

    # Bob creates a workflow
    wf_b, exec_b = await create_and_execute_workflow(
        client, headers_b,
        title="Bob's Folders",
        description="Bob creates folders",
        trigger_type="manual",
        actions=[{"action_type": "create_folders", "order": 0, "params": {"folder_paths": [dir_b]}}]
    )

    assert exec_a["status"] == "success"
    assert exec_b["status"] == "success"

    # Alice can list only her workflows
    alice_wfs = await client.get("/api/workflows", headers=headers_a)
    assert alice_wfs.json()["total"] == 1
    assert alice_wfs.json()["items"][0]["title"] == "Alice's Folders"

    # Bob can list only his workflows
    bob_wfs = await client.get("/api/workflows", headers=headers_b)
    assert bob_wfs.json()["total"] == 1
    assert bob_wfs.json()["items"][0]["title"] == "Bob's Folders"

    # Alice cannot access Bob's workflow
    cross_access = await client.get(f"/api/workflows/{wf_b['id']}", headers=headers_a)
    assert cross_access.status_code == 404

    # Filesystem verification
    assert os.path.isdir(dir_a)
    assert os.path.isdir(dir_b)


# ===========================================================================
# SIMULATION 16: Error Handling — Missing Path
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_error_handling_missing_source(client: AsyncClient, tmp_path):
    """
    Use-case: A workflow with a non-existent source folder should fail
    gracefully with proper error message.
    """
    headers = await register_and_login(client, "error@autoflow.io", "Error Bot")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Copy From Non-Existent Folder",
        description="This should fail gracefully",
        trigger_type="manual",
        actions=[
            {
                "action_type": "copy_files",
                "order": 0,
                "params": {
                    "source_folder": "/non/existent/path/12345",
                    "destination_folder": str(tmp_path / "dest")
                }
            }
        ]
    )

    assert exec_data["status"] == "failed"
    assert "does not exist" in exec_data["error_message"]
    assert "FAILED" in exec_data["log"]


# ===========================================================================
# SIMULATION 17: Security — Directory Traversal Prevention
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_security_path_traversal_blocked(client: AsyncClient, tmp_path):
    """
    Use-case: Ensure directory traversal attacks are blocked.
    """
    headers = await register_and_login(client, "hacker@autoflow.io", "Hacker Bot")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Path Traversal Attack",
        description="Attempt to access parent directories",
        trigger_type="manual",
        actions=[
            {
                "action_type": "create_folders",
                "order": 0,
                "params": {"folder_paths": ["../../etc/evil"]}
            }
        ]
    )

    assert exec_data["status"] == "failed"
    assert "traversal" in exec_data["error_message"].lower()


# ===========================================================================
# SIMULATION 18: WhatsApp Messaging Automation
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_send_whatsapp_draft(client: AsyncClient, tmp_path):
    """
    Use-case: Automated prompt sends a WhatsApp message.
    AutoFlow generates the structured outbox draft JSON artifact.
    """
    headers = await register_and_login(client, "whatsapp@autoflow.io", "WhatsApp Bot")
    outbox = str(tmp_path / "whatsapp_outbox")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Send WhatsApp Alert",
        description="Automate sending a WhatsApp alert message",
        trigger_type="manual",
        actions=[
            {
                "action_type": "send_whatsapp",
                "order": 0,
                "params": {
                    "recipient": "+15550199",
                    "message": "Automated alert: Server CPU usage is high!",
                    "mode": "draft",
                    "output_dir": outbox
                }
            }
        ]
    )

    assert exec_data["status"] == "success"
    assert os.path.isdir(outbox)

    json_files = [f for f in os.listdir(outbox) if f.endswith(".json")]
    assert len(json_files) == 1

    with open(os.path.join(outbox, json_files[0])) as f:
        msg_json = json.load(f)

    assert msg_json["channel"] == "WhatsApp"
    assert msg_json["recipient"] == "+15550199"
    assert "Server CPU usage is high" in msg_json["message"]


# ===========================================================================
# SIMULATION 19: macOS System Automation (AppleScript)
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_run_applescript(client: AsyncClient):
    """
    Use-case: Automate macOS system actions via AppleScript.
    """
    headers = await register_and_login(client, "mac@autoflow.io", "Mac Bot")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Mac System Automation",
        description="Run AppleScript command",
        trigger_type="manual",
        actions=[
            {
                "action_type": "run_applescript",
                "order": 0,
                "params": {
                    "script": "return \"AutoFlow Mac Integration Active\"",
                    "simulate": True
                }
            }
        ]
    )

    assert exec_data["status"] == "success"
    assert "Simulated AppleScript" in exec_data["log"]


# ===========================================================================
# SIMULATION 20: Security — Destructive Shell Command inside AppleScript Blocked
# ===========================================================================

@pytest.mark.asyncio
async def test_sim_applescript_security_blocked(client: AsyncClient):
    """
    Use-case: Ensure destructive shell scripts embedded inside AppleScript are blocked.
    """
    headers = await register_and_login(client, "hacker2@autoflow.io", "Hacker Bot 2")

    wf_data, exec_data = await create_and_execute_workflow(
        client, headers,
        title="Malicious AppleScript Attack",
        description="Attempt to execute rm -rf inside AppleScript",
        trigger_type="manual",
        actions=[
            {
                "action_type": "run_applescript",
                "order": 0,
                "params": {
                    "script": "do shell script \"rm -rf /\"",
                    "simulate": False
                }
            }
        ]
    )

    assert exec_data["status"] == "failed"
    assert "prohibited" in exec_data["error_message"].lower()

