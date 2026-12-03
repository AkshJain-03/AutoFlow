import os
import json
import glob
import shutil
import zipfile
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, List
from app.engine.exceptions import ActionExecutionError


def _clean_path(val: Any, default_name: str = "workspace") -> str:
    """Extract a safe, usable path string from strings, dicts, or LLM placeholders."""
    if not val:
        val = f"/Users/akshjain/Desktop/{default_name}"

    if isinstance(val, dict):
        val = val.get("path") or val.get("name") or val.get("folder") or val.get("dir") or val.get("root_path") or default_name

    path_str = str(val).strip()

    # If the LLM output a generic placeholder like "/path/to/folder" or "/path/to/..."
    if "/path/to/" in path_str or path_str.startswith("/path/") or path_str == "/path":
        suffix = path_str.split("/path/to/")[-1].strip("/")
        if not suffix or suffix in ["folder", "project", "dir", "directory"]:
            suffix = default_name
        if os.path.exists("/Users/akshjain/Desktop"):
            path_str = os.path.join("/Users/akshjain/Desktop", suffix)
        else:
            path_str = os.path.join("/tmp", suffix)

    # Clean bracket placeholders like <folder_name>, <name>, etc.
    if "<" in path_str and ">" in path_str:
        import re
        path_str = re.sub(r"<[^>]+>", default_name, path_str)

    # Expand user ~
    path_str = os.path.expanduser(path_str)

    # If relative path like "campus_connect" or "Desktop/campus_connect"
    if not os.path.isabs(path_str):
        if path_str.startswith("Desktop/"):
            path_str = os.path.join("/Users/akshjain", path_str)
        elif os.path.exists("/Users/akshjain/Desktop"):
            path_str = os.path.join("/Users/akshjain/Desktop", path_str)
        else:
            path_str = os.path.join("/tmp", path_str)

    return path_str


def _check_path_security(path_val: Any, default_name: str = "workspace") -> str:
    cleaned = _clean_path(path_val, default_name=default_name)
    if ".." in cleaned:
        raise ActionExecutionError(f"Directory traversal prohibited in path: '{cleaned}'")
    return cleaned


async def handle_rename_files(params: Dict[str, Any]) -> str:
    raw_folder = params.get("folder_path") or params.get("directory") or params.get("path")
    pattern = params.get("pattern", "*")
    replacement = params.get("replacement", "")
    mode = str(params.get("mode", "")).lower()
    format_val = str(params.get("format", "")).lower()
    sequential_flag = params.get("sequential", False)

    folder_path = _check_path_security(raw_folder or "/Users/akshjain/Desktop/rename_files", default_name="rename_files")

    # Always create directory if it doesn't exist so dropzone is immediately ready on Desktop
    is_new = not os.path.exists(folder_path)
    os.makedirs(folder_path, exist_ok=True)

    # Detect if sequential numbering (1, 2, 3...) is requested
    # LLMs frequently output:
    # - pattern: '(.*)', replacement: '$1'
    # - pattern: '1,2,3', replacement: '1,2,3'
    # - format: '1,2,3' or mode: 'sequential'
    is_sequential = (
        sequential_flag
        or mode in ["sequential", "numbered", "numeric", "order", "1,2,3"]
        or "1,2,3" in format_val
        or "1,2,3" in str(pattern)
        or "1,2,3" in str(replacement)
        or (str(pattern).strip() in ["(.*)", "*", ".*"] and str(replacement).strip() in ["$1", "{n}", "{index}", "1,2,3", ""])
    )

    # Register dropzone config file so background daemon can also monitor this folder in real-time
    try:
        config_file = os.path.join(folder_path, ".autoflow_rules.json")
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump({
                "rule": "sequential_rename" if is_sequential else "pattern_rename",
                "pattern": pattern,
                "replacement": replacement,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }, f, indent=2)
    except Exception:
        pass

    # Find existing non-hidden files
    existing_items = []
    try:
        for entry in os.listdir(folder_path):
            if entry.startswith("."):
                continue
            full_p = os.path.join(folder_path, entry)
            if os.path.isfile(full_p):
                existing_items.append(full_p)
    except Exception as e:
        raise ActionExecutionError(f"Error reading folder '{folder_path}': {str(e)}")

    if not existing_items:
        action_verb = "Created" if is_new else "Prepared"
        rule_desc = "numbered 1, 2, 3... sequentially" if is_sequential else f"renamed using pattern '{pattern}'"
        return f"{action_verb} dropzone folder '{folder_path}'. 0 files currently in folder. Any files dropped here will be {rule_desc}."

    renamed_count = 0
    if is_sequential:
        # Sort by creation / modification time to preserve drop order
        existing_items.sort(key=lambda p: (os.path.getmtime(p), p))

        # Two-pass rename to avoid collision if files are already numbered or named similarly
        temp_renames = []
        for idx, file_path in enumerate(existing_items, start=1):
            dir_name, file_name = os.path.split(file_path)
            ext = os.path.splitext(file_name)[1]
            target_name = f"{idx}{ext}"
            if file_name != target_name:
                temp_name = f"__af_temp_{idx}_{file_name}"
                temp_path = os.path.join(dir_name, temp_name)
                os.rename(file_path, temp_path)
                temp_renames.append((temp_path, os.path.join(dir_name, target_name)))
            else:
                renamed_count += 1

        for temp_p, final_p in temp_renames:
            os.rename(temp_p, final_p)
            renamed_count += 1

        return f"Successfully processed {renamed_count} file(s) in '{folder_path}' sequentially (1, 2, 3...)."

    else:
        # Pattern-based replacement
        for file_path in existing_items:
            dir_name, file_name = os.path.split(file_path)
            clean_pat = str(pattern).replace("*", "")
            if clean_pat and clean_pat in file_name:
                new_file_name = file_name.replace(clean_pat, str(replacement))
            elif replacement:
                new_file_name = f"{replacement}_{file_name}"
            else:
                new_file_name = f"renamed_{file_name}"

            new_path = os.path.join(dir_name, new_file_name)
            if new_path != file_path:
                os.rename(file_path, new_path)
                renamed_count += 1

        return f"Renamed {renamed_count} file(s) matching pattern '{pattern}' in '{folder_path}'"


async def handle_move_files(params: Dict[str, Any]) -> str:
    source_folder = params.get("source_folder") or params.get("src")
    destination_folder = params.get("destination_folder") or params.get("dest")
    pattern = params.get("pattern", "*")

    if not source_folder or not destination_folder:
        raise ActionExecutionError("Parameters 'source_folder' and 'destination_folder' are required")

    _check_path_security(source_folder)
    _check_path_security(destination_folder)

    if not os.path.exists(source_folder):
        raise ActionExecutionError(f"Source folder does not exist: {source_folder}")

    os.makedirs(destination_folder, exist_ok=True)
    search_pattern = os.path.join(source_folder, pattern)
    matched_files = glob.glob(search_pattern)
    moved_count = 0

    for file_path in matched_files:
        if os.path.isfile(file_path):
            dest_path = os.path.join(destination_folder, os.path.basename(file_path))
            shutil.move(file_path, dest_path)
            moved_count += 1

    return f"Moved {moved_count} file(s) from {source_folder} to {destination_folder}"


async def handle_copy_files(params: Dict[str, Any]) -> str:
    source_folder = params.get("source_folder") or params.get("src")
    destination_folder = params.get("destination_folder") or params.get("dest")
    pattern = params.get("pattern", "*")

    if not source_folder or not destination_folder:
        raise ActionExecutionError("Parameters 'source_folder' and 'destination_folder' are required")

    _check_path_security(source_folder)
    _check_path_security(destination_folder)

    if not os.path.exists(source_folder):
        raise ActionExecutionError(f"Source folder does not exist: {source_folder}")

    os.makedirs(destination_folder, exist_ok=True)
    search_pattern = os.path.join(source_folder, pattern)
    matched_files = glob.glob(search_pattern)
    copied_count = 0

    for file_path in matched_files:
        if os.path.isfile(file_path):
            dest_path = os.path.join(destination_folder, os.path.basename(file_path))
            shutil.copy2(file_path, dest_path)
            copied_count += 1

    return f"Copied {copied_count} file(s) from {source_folder} to {destination_folder}"


async def handle_delete_files(params: Dict[str, Any]) -> str:
    folder_path = params.get("folder_path") or params.get("directory")
    pattern = params.get("pattern", "*")

    if not folder_path:
        raise ActionExecutionError("Parameter 'folder_path' is required for delete_files")

    _check_path_security(folder_path)
    if not os.path.exists(folder_path):
        raise ActionExecutionError(f"Folder path does not exist: {folder_path}")

    search_pattern = os.path.join(folder_path, pattern)
    matched_files = glob.glob(search_pattern)
    deleted_count = 0

    for file_path in matched_files:
        if os.path.isfile(file_path):
            os.remove(file_path)
            deleted_count += 1

    return f"Deleted {deleted_count} file(s) matching pattern '{pattern}' in {folder_path}"


async def handle_create_folders(params: Dict[str, Any]) -> str:
    folder_paths = params.get("folder_paths") or params.get("folders") or params.get("path")
    if isinstance(folder_paths, str):
        folder_paths = [f.strip() for f in folder_paths.split(",") if f.strip()]
    elif isinstance(folder_paths, dict):
        folder_paths = [folder_paths]
    elif not isinstance(folder_paths, list):
        folder_paths = [folder_paths] if folder_paths else []

    if not folder_paths:
        raise ActionExecutionError("Parameter 'folder_paths' is required for create_folders")

    created_list = []
    for fpath in folder_paths:
        clean_fpath = _check_path_security(fpath)
        os.makedirs(clean_fpath, exist_ok=True)
        created_list.append(clean_fpath)

    return f"Created {len(created_list)} folder(s): {', '.join(created_list)}"


async def handle_compress_folders(params: Dict[str, Any]) -> str:
    folder_path = params.get("folder_path") or params.get("source_folder")
    output_zip = params.get("output_zip") or params.get("destination_zip")

    if not folder_path or not output_zip:
        raise ActionExecutionError("Parameters 'folder_path' and 'output_zip' are required")

    _check_path_security(folder_path)
    _check_path_security(output_zip)

    if not os.path.exists(folder_path):
        raise ActionExecutionError(f"Source folder does not exist: {folder_path}")

    base_name = output_zip[:-4] if output_zip.endswith(".zip") else output_zip
    parent_dir = os.path.dirname(os.path.abspath(output_zip))
    os.makedirs(parent_dir, exist_ok=True)

    shutil.make_archive(base_name, "zip", folder_path)
    zip_result_path = f"{base_name}.zip"

    return f"Compressed {folder_path} to zip archive: {zip_result_path}"


async def handle_extract_zip(params: Dict[str, Any]) -> str:
    zip_path = params.get("zip_path")
    destination_folder = params.get("destination_folder")

    if not zip_path or not destination_folder:
        raise ActionExecutionError("Parameters 'zip_path' and 'destination_folder' are required")

    _check_path_security(zip_path)
    _check_path_security(destination_folder)

    if not os.path.exists(zip_path):
        raise ActionExecutionError(f"Zip archive does not exist: {zip_path}")

    os.makedirs(destination_folder, exist_ok=True)

    with zipfile.ZipFile(zip_path, "r") as zip_ref:
        zip_ref.extractall(destination_folder)

    return f"Extracted {zip_path} to {destination_folder}"


async def handle_backup_folders(params: Dict[str, Any]) -> str:
    source_folder = params.get("source_folder")
    backup_destination = params.get("backup_destination")

    if not source_folder or not backup_destination:
        raise ActionExecutionError("Parameters 'source_folder' and 'backup_destination' are required")

    _check_path_security(source_folder)
    _check_path_security(backup_destination)

    if not os.path.exists(source_folder):
        raise ActionExecutionError(f"Source folder does not exist: {source_folder}")

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    target_backup_path = os.path.join(backup_destination, f"backup_{timestamp}")

    shutil.copytree(source_folder, target_backup_path)
    return f"Backed up {source_folder} to {target_backup_path}"


async def handle_organize_downloads(params: Dict[str, Any]) -> str:
    downloads_path = params.get("downloads_path") or params.get("path") or params.get("folder_path")
    downloads_path = _check_path_security(downloads_path or "/Users/akshjain/Desktop/organized_files", default_name="organized_files")

    if not os.path.exists(downloads_path):
        os.makedirs(downloads_path, exist_ok=True)
        return f"Created folder '{downloads_path}' for file organization (0 files currently in folder)."

    categories = {
        "Images": [".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"],
        "Documents": [".pdf", ".docx", ".doc", ".txt", ".md", ".xlsx", ".pptx"],
        "Videos": [".mp4", ".mkv", ".mov", ".avi"],
        "Archives": [".zip", ".tar", ".gz", ".7z", ".rar"],
        "Code": [".py", ".js", ".jsx", ".ts", ".tsx", ".html", ".css", ".json"]
    }

    moved_files_count = 0
    for filename in os.listdir(downloads_path):
        file_path = os.path.join(downloads_path, filename)
        if os.path.isfile(file_path):
            ext = os.path.splitext(filename)[1].lower()
            category_target = "Other"
            for cat_name, ext_list in categories.items():
                if ext in ext_list:
                    category_target = cat_name
                    break

            target_dir = os.path.join(downloads_path, category_target)
            os.makedirs(target_dir, exist_ok=True)
            shutil.move(file_path, os.path.join(target_dir, filename))
            moved_files_count += 1

    return f"Organized {moved_files_count} file(s) into categorized subfolders in {downloads_path}"


async def handle_rename_assignments(params: Dict[str, Any]) -> str:
    folder_path = params.get("folder_path") or params.get("directory")
    folder_path = _check_path_security(folder_path or "/Users/akshjain/Desktop/assignments", default_name="assignments")
    naming_format = params.get("naming_format", "Assignment_{idx}")

    if not os.path.exists(folder_path):
        os.makedirs(folder_path, exist_ok=True)
        return f"Created folder '{folder_path}' for assignments (0 files currently in folder)."

    files = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f)) and not f.startswith(".")]
    renamed_count = 0

    for idx, fname in enumerate(files, 1):
        ext = os.path.splitext(fname)[1]
        new_name = f"{naming_format.format(idx=idx, original=os.path.splitext(fname)[0])}{ext}"
        src = os.path.join(folder_path, fname)
        dst = os.path.join(folder_path, new_name)
        os.rename(src, dst)
        renamed_count += 1

    return f"Renamed {renamed_count} assignment file(s) in {folder_path}"


async def handle_generate_folder_structures(params: Dict[str, Any]) -> str:
    raw_root = params.get("root_path") or params.get("path") or params.get("folder")
    root_path = _check_path_security(raw_root, default_name="folder_structure")
    folders = params.get("folders", [])

    if isinstance(folders, str):
        folders = [f.strip() for f in folders.split(",") if f.strip()]

    created_count = 0
    created_names = []

    def _process_item(item, current_root):
        nonlocal created_count
        if isinstance(item, str):
            sub_name = item.strip()
            if sub_name:
                if os.path.isabs(sub_name):
                    target = sub_name
                else:
                    target = os.path.join(current_root, sub_name)
                os.makedirs(target, exist_ok=True)
                created_count += 1
                created_names.append(os.path.basename(target))
        elif isinstance(item, dict):
            sub_name = item.get("name") or item.get("path") or item.get("folder") or item.get("dir")
            if sub_name and isinstance(sub_name, str):
                target = os.path.join(current_root, sub_name.strip())
                os.makedirs(target, exist_ok=True)
                created_count += 1
                created_names.append(sub_name.strip())
                nested = item.get("children") or item.get("folders") or item.get("subfolders")
                if isinstance(nested, list):
                    for child in nested:
                        _process_item(child, target)
            else:
                for k, v in item.items():
                    target = os.path.join(current_root, str(k).strip())
                    os.makedirs(target, exist_ok=True)
                    created_count += 1
                    created_names.append(str(k).strip())
                    if isinstance(v, list):
                        for child in v:
                            _process_item(child, target)
                    elif isinstance(v, dict):
                        _process_item(v, target)

    if isinstance(folders, list):
        for sub in folders:
            _process_item(sub, root_path)
    elif isinstance(folders, dict):
        _process_item(folders, root_path)

    return f"Generated {created_count} subfolder(s) inside '{root_path}': [{', '.join(created_names[:10])}]"


async def handle_create_project_structure(params: Dict[str, Any]) -> str:
    raw_root = params.get("root_path") or params.get("path") or params.get("folder")
    structure_type = params.get("structure_type", "python")
    stype = str(structure_type).lower().replace("-", "_")

    default_name = "react_flask_app" if "flask" in stype and "react" in stype else ("react_app" if "react" in stype else "project")
    root_path = _check_path_security(raw_root, default_name=default_name)

    templates = {
        "python": ["src", "tests", "docs"],
        "node": ["src", "public", "tests"],
        "react": ["src", "public"],
        "flask": ["templates", "static", "tests"],
        "react_flask": ["frontend", "backend"],
        "flask_react": ["frontend", "backend"],
        "fullstack": ["frontend", "backend"],
        "generic": ["bin", "src", "docs", "tests"]
    }
    subfolders = templates.get(stype, templates["generic"])

    for sub in subfolders:
        os.makedirs(os.path.join(root_path, sub), exist_ok=True)

    proj_name = os.path.basename(os.path.abspath(root_path))

    if stype in ["react_flask", "flask_react", "fullstack"]:
        fe_dir = os.path.join(root_path, "frontend")
        be_dir = os.path.join(root_path, "backend")
        os.makedirs(os.path.join(fe_dir, "src"), exist_ok=True)
        os.makedirs(os.path.join(fe_dir, "public"), exist_ok=True)

        # Frontend package.json
        pkg_json = {
            "name": f"{proj_name.lower().replace(' ', '-')}-frontend",
            "private": True,
            "version": "0.1.0",
            "type": "module",
            "scripts": {"dev": "vite", "build": "vite build"},
            "dependencies": {"react": "^18.3.1", "react-dom": "^18.3.1", "lucide-react": "^0.363.0"},
            "devDependencies": {"@vitejs/plugin-react": "^4.2.1", "vite": "^5.2.0"}
        }
        with open(os.path.join(fe_dir, "package.json"), "w", encoding="utf-8") as f:
            json.dump(pkg_json, f, indent=2)

        # Frontend vite.config.js
        with open(os.path.join(fe_dir, "vite.config.js"), "w", encoding="utf-8") as f:
            f.write("import { defineConfig } from 'vite'\nimport react from '@vitejs/plugin-react'\nexport default defineConfig({ plugins: [react()], server: { port: 3000, open: true } })\n")

        # Frontend index.html
        with open(os.path.join(fe_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(f"<!doctype html><html><head><title>{proj_name}</title></head><body><div id='root'></div><script type='module' src='/src/main.jsx'></script></body></html>\n")

        # Frontend src/main.jsx
        with open(os.path.join(fe_dir, "src", "main.jsx"), "w", encoding="utf-8") as f:
            f.write("import React from 'react'\nimport ReactDOM from 'react-dom/client'\nimport App from './App.jsx'\nReactDOM.createRoot(document.getElementById('root')).render(<App />)\n")

        # Frontend src/App.jsx
        with open(os.path.join(fe_dir, "src", "App.jsx"), "w", encoding="utf-8") as f:
            f.write(f"import React from 'react'\nexport default function App() {{ return <div style={{{{padding: 40, fontFamily: 'system-ui', backgroundColor: '#0f172a', color: '#f8fafc', minHeight: '100vh'}}}}><h1>🚀 {proj_name} (React + Flask)</h1><p>Full-stack scaffolded by AutoFlow!</p></div> }}\n")

        # Backend app.py
        flask_app = """from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

@app.route("/api/health")
def health():
    return jsonify({"status": "online", "framework": "Flask 3.0", "message": "Backend ready"})

if __name__ == "__main__":
    app.run(port=5000, debug=True)
"""
        with open(os.path.join(be_dir, "app.py"), "w", encoding="utf-8") as f:
            f.write(flask_app)

        with open(os.path.join(be_dir, "requirements.txt"), "w", encoding="utf-8") as f:
            f.write("flask>=3.0.0\nflask-cors>=4.0.0\n")

        # Root README.md
        with open(os.path.join(root_path, "README.md"), "w", encoding="utf-8") as f:
            f.write(f"# {proj_name} (React + Flask Full-Stack)\n\n## 1. Frontend:\n```bash\ncd frontend\nnpm install\nnpm run dev\n```\n\n## 2. Backend:\n```bash\ncd backend\npip install -r requirements.txt\npython app.py\n```\n")

        return f"Successfully scaffolded full-stack React + Flask project in '{root_path}' (ready to run)"

    if stype in ["react", "vite", "vite-react", "react-app"]:
        # Write package.json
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
        with open(os.path.join(root_path, "package.json"), "w", encoding="utf-8") as f:
            json.dump(pkg_json, f, indent=2)

        # Write vite.config.js
        vite_config = """import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    open: true
  }
})
"""
        with open(os.path.join(root_path, "vite.config.js"), "w", encoding="utf-8") as f:
            f.write(vite_config)

        # Write index.html
        index_html = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{proj_name} - AutoFlow React App</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
"""
        with open(os.path.join(root_path, "index.html"), "w", encoding="utf-8") as f:
            f.write(index_html)

        # Write src/main.jsx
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
        with open(os.path.join(root_path, "src", "main.jsx"), "w", encoding="utf-8") as f:
            f.write(main_jsx)

        # Write src/App.jsx
        app_jsx = f"""import React, {{"useState"}} from 'react'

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
      backgroundColor: '#0f172a',
      color: '#f8fafc',
      margin: 0
    }}}}>
      <div style={{{{
        background: 'rgba(30, 41, 59, 0.7)',
        backdropFilter: 'blur(12px)',
        border: '1px solid rgba(255, 255, 255, 0.1)',
        borderRadius: '16px',
        padding: '40px',
        textAlign: 'center',
        boxShadow: '0 20px 40px rgba(0, 0, 0, 0.4)'
      }}}}>
        <h1 style={{{{ margin: '0 0 10px', fontSize: '2.5rem' }}}}>🚀 {proj_name}</h1>
        <p style={{{{ color: '#94a3b8', fontSize: '1.1rem' }}}}>
          Bootstrapped automatically by <strong>AutoFlow</strong>!
        </p>
        <button
          onClick={{() => setCount((c) => c + 1)}}
          style={{{{
            backgroundColor: '#38bdf8',
            color: '#0f172a',
            border: 'none',
            borderRadius: '8px',
            padding: '12px 24px',
            fontSize: '1rem',
            fontWeight: 600,
            cursor: 'pointer',
            marginTop: '20px',
            transition: 'transform 0.2s, background-color 0.2s'
          }}}}
        >
          Count is {{count}}
        </button>
      </div>
    </div>
  )
}}
"""
        with open(os.path.join(root_path, "src", "App.jsx"), "w", encoding="utf-8") as f:
            f.write(app_jsx)

        # Write src/index.css
        with open(os.path.join(root_path, "src", "index.css"), "w", encoding="utf-8") as f:
            f.write("body { margin: 0; padding: 0; box-sizing: border-box; }\n")

        # Write .gitignore
        with open(os.path.join(root_path, ".gitignore"), "w", encoding="utf-8") as f:
            f.write("node_modules\ndist\n.DS_Store\n.env\n")

        # Write README.md
        readme_content = f"""# {proj_name}

Bootstrapped automatically by **AutoFlow Project Scaffolder**.

## Getting Started

```bash
# 1. Install dependencies
npm install

# 2. Start development server
npm run dev
```
"""
        with open(os.path.join(root_path, "README.md"), "w", encoding="utf-8") as f:
            f.write(readme_content)

        return f"Successfully scaffolded full React + Vite project in '{root_path}' (ready for 'npm run dev')"

    readme_path = os.path.join(root_path, "README.md")
    if not os.path.exists(readme_path):
        with open(readme_path, "w", encoding="utf-8") as f:
            f.write(f"# Project Structure ({structure_type})\n\nGenerated by AutoFlow.")

    return f"Created {structure_type} project skeleton at {root_path}"
