from enum import Enum


class TriggerType(str, Enum):
    MANUAL = "manual"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    SPECIFIC_DATE = "specific_date"
    ON_STARTUP = "on_startup"


class ActionType(str, Enum):
    RENAME_FILES = "rename_files"
    MOVE_FILES = "move_files"
    COPY_FILES = "copy_files"
    DELETE_FILES = "delete_files"
    CREATE_FOLDERS = "create_folders"
    COMPRESS_FOLDERS = "compress_folders"
    EXTRACT_ZIP = "extract_zip"
    MERGE_PDFS = "merge_pdfs"
    CONVERT_MD_TO_PDF = "convert_md_to_pdf"
    GENERATE_README = "generate_readme"
    GENERATE_QR_CODE = "generate_qr_code"
    GIT_COMMIT = "git_commit"
    GIT_PUSH = "git_push"
    BACKUP_FOLDERS = "backup_folders"
    CREATE_PROJECT_STRUCTURE = "create_project_structure"
    ORGANIZE_DOWNLOADS = "organize_downloads"
    RENAME_ASSIGNMENTS = "rename_assignments"
    GENERATE_FOLDER_STRUCTURES = "generate_folder_structures"
    GENERATE_REPORTS = "generate_reports"
    SEND_EMAIL = "send_email"
    GENERATE_COLD_EMAILS = "generate_cold_emails"
    RUN_APPLESCRIPT = "run_applescript"
    SEND_WHATSAPP = "send_whatsapp"
    AUTO_CONVERT_TO_PDF = "auto_convert_to_pdf"


class ExecutionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


SUPPORTED_OLLAMA_MODELS = ["llama3", "mistral", "qwen", "gemma"]
