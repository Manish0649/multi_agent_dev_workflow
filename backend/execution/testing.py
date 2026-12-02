import os
import subprocess
import sys

from backend.config import get_settings
from backend.execution.workspace import project_root


ALLOWED_COMMANDS = {
    "pytest": [sys.executable, "-m", "pytest", "-q"],
    "python -m pytest": [sys.executable, "-m", "pytest", "-q"],
    "npm test": ["npm", "test", "--", "--run"],
}


def _run_preflight(cwd, env, timeout):
    """Catch syntax and application-import errors before pytest loads conftest."""
    compile_result = subprocess.run(
        [sys.executable, "-m", "compileall", "-q", "."],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
        shell=False,
        env=env,
    )
    if compile_result.returncode != 0:
        return {
            "passed": False,
            "stage": "python_compilation",
            "return_code": compile_result.returncode,
            "stdout": compile_result.stdout[-12000:],
            "stderr": compile_result.stderr[-12000:],
        }

    # Support the common generated FastAPI layouts without assuming every
    # generated project is a FastAPI application.
    candidates = [
        ("app/main.py", "app.main"),
        ("backend/app/main.py", "backend.app.main"),
        ("backend/main.py", "backend.main"),
    ]
    module = next(
        (module for relative_path, module in candidates if (cwd / relative_path).is_file()),
        None,
    )
    if module is None:
        return {
            "passed": True,
            "stage": "python_compilation",
            "return_code": 0,
            "stdout": compile_result.stdout[-12000:],
            "stderr": compile_result.stderr[-12000:],
        }

    import_result = subprocess.run(
        [sys.executable, "-c", f"import {module}"],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
        shell=False,
        env=env,
    )
    return {
        "passed": import_result.returncode == 0,
        "stage": "application_import",
        "return_code": import_result.returncode,
        "stdout": import_result.stdout[-12000:],
        "stderr": import_result.stderr[-12000:],
    }


def run_checks(project_id: str, requested_command: str = "pytest") -> dict:
    if requested_command not in ALLOWED_COMMANDS:
        return {
            "passed": False,
            "command": requested_command,
            "return_code": None,
            "stdout": "",
            "stderr": (
                "Command is not allowlisted. Allowed: "
                + ", ".join(ALLOWED_COMMANDS)
            ),
        }

    cwd = project_root(project_id)
    command = ALLOWED_COMMANDS[requested_command].copy()

    if requested_command in ("pytest", "python -m pytest"):
        test_directories = [cwd / "tests", cwd / "backend" / "tests"]
        test_dir = next(
            (directory for directory in test_directories if directory.is_dir()),
            None,
        )
        if test_dir is None:
            return {
                "passed": False,
                "command": requested_command,
                "return_code": None,
                "stdout": "",
                "stderr": "No tests directory found. Checked: tests/ and backend/tests/.",
            }
        command.append(str(test_dir))

    env = os.environ.copy()
    test_data_dir = cwd / ".test-data"
    test_data_dir.mkdir(parents=True, exist_ok=True)
    sqlite_path = (test_data_dir / "automated-tests.db").resolve().as_posix()
    env["DATABASE_URL"] = f"sqlite:///{sqlite_path}"
    env["SQLALCHEMY_DATABASE_URL"] = f"sqlite:///{sqlite_path}"
    existing_pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = (
        str(cwd) if not existing_pythonpath
        else str(cwd) + os.pathsep + existing_pythonpath
    )

    timeout = get_settings().command_timeout_seconds

    try:
        if requested_command in ("pytest", "python -m pytest"):
            preflight = _run_preflight(cwd, env, timeout)
            if not preflight["passed"]:
                return {
                    "passed": False,
                    "command": requested_command,
                    "return_code": preflight["return_code"],
                    "stdout": preflight["stdout"],
                    "stderr": preflight["stderr"],
                    "stage": preflight["stage"],
                    "database": "SQLite (isolated generated-project test database)",
                }

        result = subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
            env=env,
        )
        return {
            "passed": result.returncode == 0,
            "command": requested_command,
            "return_code": result.returncode,
            "stdout": result.stdout[-12000:],
            "stderr": result.stderr[-12000:],
            "stage": "pytest" if requested_command != "npm test" else "npm_test",
            "database": "SQLite (isolated generated-project test database)",
        }

    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout or ""
        stderr = exc.stderr or ""
        if isinstance(stdout, bytes):
            stdout = stdout.decode("utf-8", errors="replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", errors="replace")
        return {
            "passed": False,
            "command": requested_command,
            "return_code": None,
            "stdout": stdout[-12000:],
            "stderr": (
                stderr + f"\nCommand timed out after {timeout} seconds."
            )[-12000:],
            "database": "SQLite (isolated generated-project test database)",
        }

    except FileNotFoundError as exc:
        return {
            "passed": False,
            "command": requested_command,
            "return_code": None,
            "stdout": "",
            "stderr": f"Required executable not found: {exc}",
        }
