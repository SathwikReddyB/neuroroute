"""Subprocess Python runner in a temporary directory with syntax check and timeout."""

from __future__ import annotations

import ast
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from pydantic import BaseModel


_FENCE_RE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", flags=re.DOTALL | re.IGNORECASE)


class CodeRunResult(BaseModel):
    """Result of syntax-checking and running generated Python code in a subprocess."""

    success: bool
    syntax_ok: bool
    timed_out: bool = False
    returncode: int | None = None
    stdout: str = ""
    stderr: str = ""
    latency_ms: float = 0.0
    error: str | None = None


def extract_code_block(text: str) -> str:
    """Extract Python source from fenced markdown blocks or return stripped text."""
    if not text:
        return ""
    blocks = _FENCE_RE.findall(text)
    if blocks:
        return "\n\n".join(b.strip() for b in blocks if b.strip())
    return text.strip()


def check_syntax(code: str) -> tuple[bool, str | None]:
    """Verify Python syntax via ast.parse without executing code."""
    if not code.strip():
        return False, "Empty Python code"
    try:
        ast.parse(code)
        return True, None
    except SyntaxError as exc:
        return False, f"SyntaxError (line {exc.lineno}): {exc.msg}"


def run_python_code(
    code: str,
    tests: list[str] | None = None,
    *,
    timeout_s: float = 3.0,
) -> CodeRunResult:
    """Execute Python code and optional assertion lines in a temp directory subprocess."""
    extracted = extract_code_block(code)
    combined = extracted
    if tests:
        combined = f"{extracted.rstrip()}\n\n" + "\n".join(tests) + "\n"

    syntax_ok, syntax_err = check_syntax(combined)
    if not syntax_ok:
        return CodeRunResult(
            success=False,
            syntax_ok=False,
            error=syntax_err,
        )

    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="neuroroute_code_") as tmpdir:
        script_path = Path(tmpdir) / "run_check.py"
        script_path.write_text(combined, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, str(script_path)],
                cwd=tmpdir,
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
        except subprocess.TimeoutExpired as exc:
            elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
            return CodeRunResult(
                success=False,
                syntax_ok=True,
                timed_out=True,
                stdout=(exc.stdout or "") if isinstance(exc.stdout, str) else "",
                stderr=(exc.stderr or "") if isinstance(exc.stderr, str) else "",
                latency_ms=elapsed_ms,
                error=f"Execution timed out after {timeout_s}s",
            )

    elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
    if proc.returncode == 0:
        return CodeRunResult(
            success=True,
            syntax_ok=True,
            returncode=0,
            stdout=proc.stdout.strip(),
            stderr=proc.stderr.strip(),
            latency_ms=elapsed_ms,
        )

    stderr_clean = proc.stderr.strip()
    last_line = stderr_clean.splitlines()[-1] if stderr_clean else "Non-zero exit"
    return CodeRunResult(
        success=False,
        syntax_ok=True,
        returncode=proc.returncode,
        stdout=proc.stdout.strip(),
        stderr=stderr_clean,
        latency_ms=elapsed_ms,
        error=last_line,
    )
