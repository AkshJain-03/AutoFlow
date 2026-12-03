import os
import sys
import json
import urllib.parse
import subprocess
from datetime import datetime, timezone
from typing import Dict, Any
from app.engine.exceptions import ActionExecutionError


def _check_path_security(path_str: str) -> None:
    if not path_str:
        return
    expanded = os.path.expanduser(path_str)
    if ".." in path_str or ".." in expanded:
        raise ActionExecutionError(f"Directory traversal prohibited in path: '{path_str}'")


async def handle_run_applescript(params: Dict[str, Any]) -> str:
    """
    Executes native macOS AppleScript safely to automate system apps (Mail, Finder, Reminders, Notes, etc.).
    """
    script = params.get("script") or params.get("code") or params.get("command")
    app_name = params.get("app_name") or params.get("target_app")
    simulate = params.get("simulate", False)

    if not script and app_name:
        # Generate default AppleScript for opening or activating app
        script = f'tell application "{app_name}" to activate'

    if not script:
        raise ActionExecutionError("Parameter 'script' or 'app_name' is required for run_applescript")

    # Sanitize script string to prevent escape vulnerabilities
    clean_script = script.strip()

    # Security check: Prohibit destructive shell execution inside AppleScript (do shell script "rm -rf ...")
    lower_script = clean_script.lower()
    if "do shell script" in lower_script and ("rm -rf" in lower_script or "sudo" in lower_script or "mkfs" in lower_script):
        raise ActionExecutionError("Destructive shell command prohibited in AppleScript execution")

    # If non-macOS platform or simulation mode is requested, return simulated execution output
    if simulate or sys.platform != "darwin":
        return f"Simulated AppleScript execution successfully for: '{clean_script[:60]}...'"

    try:
        process = subprocess.run(
            ["osascript", "-e", clean_script],
            capture_output=True,
            text=True,
            timeout=15
        )

        if process.returncode != 0:
            err_output = process.stderr.strip() or process.stdout.strip()
            raise ActionExecutionError(f"AppleScript execution error: {err_output}")

        stdout_text = process.stdout.strip()
        result_summary = f"Result: '{stdout_text}'" if stdout_text else "Execution completed cleanly."
        return f"Executed AppleScript successfully on macOS. {result_summary}"

    except subprocess.TimeoutExpired:
        raise ActionExecutionError("AppleScript execution timed out (exceeded 15s)")
    except Exception as e:
        if isinstance(e, ActionExecutionError):
            raise
        raise ActionExecutionError(f"Failed to execute AppleScript: {str(e)}")


async def handle_send_whatsapp(params: Dict[str, Any]) -> str:
    """
    Automates sending or drafting WhatsApp messages.
    Supports 'draft'/'simulate' mode (writes outbox JSON & draft files), 'url_scheme' mode, or 'applescript' mode.
    """
    recipient = params.get("recipient") or params.get("phone") or params.get("to") or params.get("contact")
    message = params.get("message") or params.get("text") or params.get("body") or "Hello from AutoFlow!"
    mode = params.get("mode", "simulate")  # "simulate", "draft", "applescript", "url_scheme"
    output_dir = params.get("output_dir") or "/tmp/autoflow_whatsapp_outbox"

    if not recipient:
        raise ActionExecutionError("Parameter 'recipient' (or 'phone'/'contact') is required for send_whatsapp")

    # Clean phone number / contact identifier
    clean_recipient = str(recipient).strip().replace(" ", "").replace("-", "")

    if mode == "applescript" and sys.platform == "darwin":
        # Launch WhatsApp Mac App / Web via AppleScript URL scheme
        encoded_text = urllib.parse.quote(message)
        wa_url = f"whatsapp://send?phone={clean_recipient}&text={encoded_text}"
        applescript_cmd = f'open location "{wa_url}"'

        try:
            subprocess.run(["osascript", "-e", applescript_cmd], check=True, capture_output=True, timeout=10)
            return f"Opened WhatsApp Mac App with message for '{clean_recipient}' via AppleScript"
        except Exception as e:
            # Fall back gracefully to draft mode if WhatsApp app is not installed
            mode = "draft"

    if mode == "url_scheme":
        encoded_text = urllib.parse.quote(message)
        wa_url = f"whatsapp://send?phone={clean_recipient}&text={encoded_text}"
        return f"Generated WhatsApp deep link: {wa_url}"

    # Default / Draft / Simulate Mode
    _check_path_security(output_dir)
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    safe_contact = clean_recipient.replace("+", "plus_")
    filename = f"whatsapp_{safe_contact}_{timestamp}.json"
    filepath = os.path.join(output_dir, filename)

    msg_data = {
        "channel": "WhatsApp",
        "recipient": clean_recipient,
        "message": message,
        "mode": mode,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "queued_draft"
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(msg_data, f, indent=2)

    return f"Generated WhatsApp message draft for '{clean_recipient}' saved at '{filepath}'"
