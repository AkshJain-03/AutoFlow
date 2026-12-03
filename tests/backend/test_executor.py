import os
import pytest
from pathlib import Path
from httpx import AsyncClient

from app.engine.action_handlers import file_actions, doc_actions


async def get_auth_token(client: AsyncClient, email: str = "execuser@autoflow.org") -> str:
    payload = {"email": email, "password": "SecurePassword123!"}
    await client.post("/api/auth/register", json=payload)
    response = await client.post("/api/auth/login", json=payload)
    return response.json()["access_token"]


@pytest.mark.asyncio
async def test_create_folders_handler(tmp_path: Path):
    target1 = str(tmp_path / "folder1")
    target2 = str(tmp_path / "folder2")

    log = await file_actions.handle_create_folders({"folder_paths": [target1, target2]})
    assert os.path.exists(target1)
    assert os.path.exists(target2)
    assert "Created 2 folder(s)" in log


@pytest.mark.asyncio
async def test_copy_files_handler(tmp_path: Path):
    src_dir = tmp_path / "src"
    dest_dir = tmp_path / "dest"
    src_dir.mkdir()

    file1 = src_dir / "test1.txt"
    file1.write_text("Hello World")

    log = await file_actions.handle_copy_files({
        "source_folder": str(src_dir),
        "destination_folder": str(dest_dir),
        "pattern": "*.txt"
    })

    assert (dest_dir / "test1.txt").exists()
    assert (dest_dir / "test1.txt").read_text() == "Hello World"
    assert "Copied 1 file(s)" in log


@pytest.mark.asyncio
async def test_rename_files_handler(tmp_path: Path):
    folder = tmp_path / "files"
    folder.mkdir()
    f = folder / "old_name.txt"
    f.write_text("sample data")

    log = await file_actions.handle_rename_files({
        "folder_path": str(folder),
        "pattern": "old_name.txt",
        "replacement": "new_name.txt"
    })

    assert (folder / "new_name.txt").exists()
    assert not (folder / "old_name.txt").exists()
    assert "Renamed 1 file(s)" in log


@pytest.mark.asyncio
async def test_delete_files_handler(tmp_path: Path):
    folder = tmp_path / "temp"
    folder.mkdir()
    f = folder / "junk.tmp"
    f.write_text("trash")

    log = await file_actions.handle_delete_files({
        "folder_path": str(folder),
        "pattern": "*.tmp"
    })

    assert not f.exists()
    assert "Deleted 1 file(s)" in log


@pytest.mark.asyncio
async def test_compress_and_extract_handler(tmp_path: Path):
    src_dir = tmp_path / "data"
    src_dir.mkdir()
    (src_dir / "file.txt").write_text("Zip payload")

    zip_file = tmp_path / "output.zip"
    extract_dir = tmp_path / "extracted"

    log_compress = await file_actions.handle_compress_folders({
        "folder_path": str(src_dir),
        "output_zip": str(zip_file)
    })
    assert zip_file.exists()
    assert "Compressed" in log_compress

    log_extract = await file_actions.handle_extract_zip({
        "zip_path": str(zip_file),
        "destination_folder": str(extract_dir)
    })
    assert (extract_dir / "file.txt").exists()
    assert (extract_dir / "file.txt").read_text() == "Zip payload"
    assert "Extracted" in log_extract


@pytest.mark.asyncio
async def test_generate_readme_handler(tmp_path: Path):
    readme_path = tmp_path / "README.md"
    log = await doc_actions.handle_generate_readme({
        "output_path": str(readme_path),
        "project_title": "AutoFlow Engine Test",
        "description": "Testing README generator"
    })

    assert readme_path.exists()
    content = readme_path.read_text()
    assert "# AutoFlow Engine Test" in content
    assert "Testing README generator" in content
    assert "Generated README.md" in log


@pytest.mark.asyncio
async def test_generate_qr_code_handler(tmp_path: Path):
    qr_path = tmp_path / "qrcode.png"
    log = await doc_actions.handle_generate_qr_code({
        "data": "https://autoflow.org",
        "output_path": str(qr_path)
    })

    assert qr_path.exists()
    assert qr_path.stat().st_size > 0
    assert "Generated QR code" in log


@pytest.mark.asyncio
async def test_workflow_execute_endpoint(client: AsyncClient, tmp_path: Path):
    token = await get_auth_token(client, "exec_endpoint_user@autoflow.org")
    headers = {"Authorization": f"Bearer {token}"}

    target_dir = str(tmp_path / "api_test_folder")

    # Create workflow
    create_res = await client.post("/api/workflows", json={
        "title": "Folder Creator Workflow",
        "trigger_type": "manual",
        "actions": [
            {
                "action_type": "create_folders",
                "params": {"folder_paths": [target_dir]}
            }
        ]
    }, headers=headers)
    wf_id = create_res.json()["id"]

    # Execute workflow
    exec_res = await client.post(f"/api/workflows/{wf_id}/execute", headers=headers)
    assert exec_res.status_code == 200
    exec_data = exec_res.json()
    assert exec_data["status"] == "success"
    assert "Created 1 folder(s)" in exec_data["log"]
    assert os.path.exists(target_dir)


@pytest.mark.asyncio
async def test_workflow_execute_creates_execution_record(client: AsyncClient, tmp_path: Path):
    token = await get_auth_token(client, "record_user@autoflow.org")
    headers = {"Authorization": f"Bearer {token}"}
    readme_path = str(tmp_path / "RECORD_README.md")

    create_res = await client.post("/api/workflows", json={
        "title": "Doc Generator",
        "trigger_type": "manual",
        "actions": [
            {
                "action_type": "generate_readme",
                "params": {"output_path": readme_path, "project_title": "Record Test"}
            }
        ]
    }, headers=headers)
    wf_id = create_res.json()["id"]

    exec_res = await client.post(f"/api/workflows/{wf_id}/execute", headers=headers)
    exec_id = exec_res.json()["id"]

    # Retrieve execution logs via API
    get_res = await client.get(f"/api/executions/{exec_id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["status"] == "success"
    assert "Generated README.md" in get_res.json()["log"]


@pytest.mark.asyncio
async def test_workflow_execute_failure_logged(client: AsyncClient):
    token = await get_auth_token(client, "fail_user@autoflow.org")
    headers = {"Authorization": f"Bearer {token}"}

    create_res = await client.post("/api/workflows", json={
        "title": "Failing Workflow",
        "trigger_type": "manual",
        "actions": [
            {
                "action_type": "delete_files",
                "params": {"folder_path": "/nonexistent/folder/path/12345"}
            }
        ]
    }, headers=headers)
    wf_id = create_res.json()["id"]

    exec_res = await client.post(f"/api/workflows/{wf_id}/execute", headers=headers)
    assert exec_res.status_code == 200
    exec_data = exec_res.json()
    assert exec_data["status"] == "failed"
    assert "Folder path does not exist" in exec_data["error_message"]
