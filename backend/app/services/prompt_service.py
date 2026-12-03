import json
import re
from typing import Optional, Dict, Any
from fastapi import HTTPException, status
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_ollama import OllamaLLM

from app.config import settings
from shared.constants import TriggerType, ActionType


def build_system_prompt() -> str:
    trigger_list = ", ".join([t.value for t in TriggerType])
    action_list = ", ".join([a.value for a in ActionType])

    # Construct the base template without f-string brace conflicts
    return f"""You are AutoFlow AI, an expert automation architect.
Your sole job is to translate a user's natural language request into a valid JSON workflow object adhering strictly to the AutoFlow JSON Schema.

AVAILABLE TRIGGERS:
- Options: [{trigger_list}]
- Trigger Config format based on type:
  - "manual": no extra config or {{}}
  - "daily": {{"time": "HH:MM"}}
  - "weekly": {{"day_of_week": "monday"|"tuesday"|"wednesday"|"thursday"|"friday"|"saturday"|"sunday", "time": "HH:MM"}}
  - "monthly": {{"day_of_month": 1..31, "time": "HH:MM"}}
  - "specific_date": {{"specific_datetime": "YYYY-MM-DDTHH:MM:SSZ"}}
  - "on_startup": {{}}

AVAILABLE ACTIONS:
- Options: [{action_list}]

ACTION PARAMETER GUIDE:
- rename_files: {{"folder_path": str, "mode": "sequential"|"pattern", "format": "1,2,3", "pattern": str, "replacement": str}} (For sequential numbering e.g. 1,2,3 as files are dropped, use "mode": "sequential", "format": "1,2,3")
- move_files: {{"source_folder": str, "destination_folder": str, "pattern": str}}
- copy_files: {{"source_folder": str, "destination_folder": str, "pattern": str}}
- delete_files: {{"folder_path": str, "pattern": str}}
- create_folders: {{"folder_paths": list[str]}}
- compress_folders: {{"folder_path": str, "output_zip": str}}
- extract_zip: {{"zip_path": str, "destination_folder": str}}
- merge_pdfs: {{"pdf_files": list[str], "output_pdf": str}}
- convert_md_to_pdf: {{"md_path": str, "output_pdf": str}}
- generate_readme: {{"output_path": str, "project_title": str, "description": str}}
- generate_qr_code: {{"data": str, "output_path": str}}
- git_commit: {{"repo_path": str, "commit_message": str}}
- git_push: {{"repo_path": str, "remote": str, "branch": str}}
- backup_folders: {{"source_folder": str, "backup_destination": str}}
- create_project_structure: {{"root_path": str, "structure_type": "react"|"react_flask"|"flask"|"python"|"node"|"generic"}}
- organize_downloads: {{"downloads_path": str}}
- rename_assignments: {{"folder_path": str, "naming_format": str}}
- generate_folder_structures: {{"root_path": str, "folders": list[str]}} (folders MUST be an array of string folder names e.g. ["sub1", "sub2"], not dictionaries)
- generate_reports: {{"report_type": str, "output_path": str}}
- send_email: {{"recipient": str, "subject": str, "body": str}}
- generate_cold_emails: {{"csv_path": str, "subject_template": str, "body_template": str, "output_dir": str}}
- run_applescript: {{"script": str, "app_name": str}}
- send_whatsapp: {{"recipient": str, "message": str, "mode": str}}
- auto_convert_to_pdf: {{"folder_path": str, "output_dir": str, "archive_originals": bool}}

OUTPUT RULES:
1. Respond ONLY with valid JSON. Do not include markdown code fences like ```json or preambles.
2. The JSON MUST contain "title", "trigger", and "actions" keys.
3. "actions" must be an array of objects, each containing "type" and "params".
4. For directory paths, if the user mentions Desktop or does not specify an absolute path, use concrete paths on Desktop, e.g. "/Users/akshjain/Desktop/rename_files" or "/Users/akshjain/Desktop/organized_files". NEVER output angle brackets or placeholder strings like "/path/to/folder".
5. If the user asks to create or generate a folder that renames files sequentially (e.g. to 1, 2, 3 respectively as dropped), use action "rename_files" with {{"folder_path": "/Users/akshjain/Desktop/rename_files", "mode": "sequential", "format": "1,2,3"}}.
6. If the user asks to create or configure a folder to convert dropped files or documents (e.g. "convert all files into docx/pdf after dropping in them"), use action "create_folders" to create the folder if needed, and action "auto_convert_to_pdf" with {{"folder_path": "/Users/akshjain/Desktop/<folder_name>", "output_dir": "/Users/akshjain/Desktop/<folder_name>", "archive_originals": true}}. NEVER use "convert_md_to_pdf" with a directory path.

User Request: {{user_prompt}}
JSON Output:"""


def clean_json_output(raw_output: str) -> str:
    """Strip markdown code blocks or outer whitespace from LLM output."""
    cleaned = raw_output.strip()
    # Remove markdown ```json ... ``` wrapper if present
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if match:
        return match.group(1)
    # Extract first outer brace block if LLM added explanatory text
    brace_match = re.search(r"(\{.*\})", cleaned, re.DOTALL)
    if brace_match:
        return brace_match.group(1)
    return cleaned


async def parse_prompt_to_workflow(
    user_prompt: str,
    model_name: Optional[str] = None
) -> Dict[str, Any]:
    """
    Use LangChain + Ollama to parse a natural language prompt into a workflow JSON dictionary.
    Raises HTTPException(503) if Ollama server is unreachable or fails to respond.
    """
    model = model_name or settings.OLLAMA_MODEL
    base_url = settings.OLLAMA_BASE_URL
    raw_response: str = ""

    try:
        llm = OllamaLLM(
            model=model,
            base_url=base_url,
            temperature=0.1,
            timeout=30.0
        )
        system_text = build_system_prompt().replace("{user_prompt}", user_prompt)
        raw_response = await llm.ainvoke(system_text)
        cleaned_json_str = clean_json_output(raw_response)
        parsed_dict = json.loads(cleaned_json_str)
        return parsed_dict

    except (ConnectionError, OSError) as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Ollama server is unreachable at {base_url}. Please ensure Ollama is running (`ollama serve`). Details: {str(e)}"
        )
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"LLM generated invalid JSON structure. Raw response: {raw_response[:200]}"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prompt parsing error: {str(e)}"
        )
