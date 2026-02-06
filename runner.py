"""Runs Python scripts as subprocesses with output streaming."""

import subprocess
import sys
import threading


class ScriptRunner:
    """Executes a Python script in a subprocess, streaming output to callbacks."""

    def __init__(self):
        self._process: subprocess.Popen | None = None

    @property
    def is_running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    def run(self, script_path: str, on_output, on_finish):
        """Run *script_path* asynchronously.

        Args:
            script_path: Absolute path to the .py file.
            on_output:  Callable(text: str) invoked for each chunk of stdout/stderr.
            on_finish:  Callable(return_code: int) invoked when the process ends.
        """
        if self.is_running:
            return

        def _target():
            try:
                self._process = subprocess.Popen(
                    [sys.executable, script_path],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                )
                for line in self._process.stdout:
                    on_output(line)
                self._process.wait()
                on_finish(self._process.returncode)
            except Exception as exc:
                on_output(f"Error: {exc}\n")
                on_finish(-1)
            finally:
                self._process = None

        thread = threading.Thread(target=_target, daemon=True)
        thread.start()

    def stop(self):
        """Terminate the running process if any."""
        if self._process and self.is_running:
            self._process.terminate()
