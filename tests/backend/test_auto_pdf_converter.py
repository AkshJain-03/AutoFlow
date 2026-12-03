import os
import pytest
from app.engine.action_handlers.doc_actions import handle_auto_convert_to_pdf
from app.engine.dispatcher import dispatch_action
from shared.constants import ActionType


@pytest.mark.asyncio
async def test_auto_convert_to_pdf_action(tmp_path):
    dropzone = tmp_path / "dropzone"
    dropzone.mkdir()

    # Create various document types
    md_file = dropzone / "notes.md"
    md_file.write_text("# Meeting Notes\n- Discuss AutoFlow features\n- Verify PDF export")

    txt_file = dropzone / "system.txt"
    txt_file.write_text("System status: OK\nMemory: 16GB\nCPU: Metal M-series")

    # Run handler
    res = await handle_auto_convert_to_pdf({
        "folder_path": str(dropzone),
        "archive_originals": True
    })

    assert "Auto-converted 2 document(s) to PDF" in res
    assert os.path.exists(dropzone / "notes.pdf")
    assert os.path.exists(dropzone / "system.pdf")
    assert os.path.exists(dropzone / "processed_originals" / "notes.md")
    assert os.path.exists(dropzone / "processed_originals" / "system.txt")


@pytest.mark.asyncio
async def test_auto_convert_to_pdf_dispatcher(tmp_path):
    dropzone = tmp_path / "dropzone_dispatcher"
    dropzone.mkdir()

    doc_file = dropzone / "report.txt"
    doc_file.write_text("AutoFlow Dispatcher Test Report")

    res = await dispatch_action(
        ActionType.AUTO_CONVERT_TO_PDF.value,
        {"folder_path": str(dropzone), "archive_originals": False}
    )

    assert "Auto-converted 1 document(s)" in res
    assert os.path.exists(dropzone / "report.pdf")
