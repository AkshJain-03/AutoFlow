from typing import Dict, Any, Callable, Awaitable
from app.engine.exceptions import ActionExecutionError
from app.engine.action_handlers import file_actions, doc_actions, git_actions, email_actions, system_actions
from shared.constants import ActionType

ACTION_REGISTRY: Dict[str, Callable[[Dict[str, Any]], Awaitable[str]]] = {
    ActionType.RENAME_FILES.value: file_actions.handle_rename_files,
    ActionType.MOVE_FILES.value: file_actions.handle_move_files,
    ActionType.COPY_FILES.value: file_actions.handle_copy_files,
    ActionType.DELETE_FILES.value: file_actions.handle_delete_files,
    ActionType.CREATE_FOLDERS.value: file_actions.handle_create_folders,
    ActionType.COMPRESS_FOLDERS.value: file_actions.handle_compress_folders,
    ActionType.EXTRACT_ZIP.value: file_actions.handle_extract_zip,
    ActionType.BACKUP_FOLDERS.value: file_actions.handle_backup_folders,
    ActionType.CREATE_PROJECT_STRUCTURE.value: file_actions.handle_create_project_structure,
    ActionType.ORGANIZE_DOWNLOADS.value: file_actions.handle_organize_downloads,
    ActionType.RENAME_ASSIGNMENTS.value: file_actions.handle_rename_assignments,
    ActionType.GENERATE_FOLDER_STRUCTURES.value: file_actions.handle_generate_folder_structures,

    ActionType.MERGE_PDFS.value: doc_actions.handle_merge_pdfs,
    ActionType.CONVERT_MD_TO_PDF.value: doc_actions.handle_convert_md_to_pdf,
    ActionType.GENERATE_README.value: doc_actions.handle_generate_readme,
    ActionType.GENERATE_QR_CODE.value: doc_actions.handle_generate_qr_code,
    ActionType.GENERATE_REPORTS.value: doc_actions.handle_generate_reports,
    ActionType.AUTO_CONVERT_TO_PDF.value: doc_actions.handle_auto_convert_to_pdf,

    ActionType.GIT_COMMIT.value: git_actions.handle_git_commit,
    ActionType.GIT_PUSH.value: git_actions.handle_git_push,

    ActionType.SEND_EMAIL.value: email_actions.handle_send_email,
    ActionType.GENERATE_COLD_EMAILS.value: email_actions.handle_generate_cold_emails,

    ActionType.RUN_APPLESCRIPT.value: system_actions.handle_run_applescript,
    ActionType.SEND_WHATSAPP.value: system_actions.handle_send_whatsapp,
}


async def dispatch_action(action_type: str, params: Dict[str, Any]) -> str:
    """
    Dispatch an action to its registered handler.
    Raises ActionExecutionError if action_type is unsupported or handler fails.
    """
    handler = ACTION_REGISTRY.get(action_type)
    if not handler:
        raise ActionExecutionError(f"Unsupported action type: '{action_type}'")

    return await handler(params or {})
