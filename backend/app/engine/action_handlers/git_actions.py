import os
from typing import Dict, Any
from app.engine.exceptions import ActionExecutionError


def _check_path_security(path_str: str) -> None:
    if ".." in path_str:
        raise ActionExecutionError(f"Directory traversal prohibited in path: '{path_str}'")


async def handle_git_commit(params: Dict[str, Any]) -> str:
    repo_path = params.get("repo_path") or params.get("path", ".")
    commit_message = params.get("commit_message") or params.get("message", "AutoFlow automated commit")

    _check_path_security(repo_path)
    if not os.path.exists(repo_path):
        raise ActionExecutionError(f"Repository path does not exist: {repo_path}")

    try:
        import git
        repo = git.Repo(repo_path)
        repo.git.add(A=True)
        commit = repo.index.commit(commit_message)
        return f"Git commit created [{commit.hexsha[:7]}]: '{commit_message}' in {repo_path}"

    except ImportError:
        raise ActionExecutionError("gitpython package is not installed")
    except Exception as e:
        raise ActionExecutionError(f"Git commit failed: {str(e)}")


async def handle_git_push(params: Dict[str, Any]) -> str:
    repo_path = params.get("repo_path") or params.get("path", ".")
    remote_name = params.get("remote", "origin")
    branch_name = params.get("branch", "main")

    _check_path_security(repo_path)
    if not os.path.exists(repo_path):
        raise ActionExecutionError(f"Repository path does not exist: {repo_path}")

    try:
        import git
        repo = git.Repo(repo_path)
        origin = repo.remote(name=remote_name)
        push_info = origin.push(refspec=branch_name)
        return f"Git pushed to remote '{remote_name}' branch '{branch_name}' for repo {repo_path}"

    except ImportError:
        raise ActionExecutionError("gitpython package is not installed")
    except Exception as e:
        raise ActionExecutionError(f"Git push failed: {str(e)}")
