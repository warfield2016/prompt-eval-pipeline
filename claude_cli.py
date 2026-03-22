import subprocess
import time


def call_claude(prompt_text, system_prompt, model="sonnet", timeout=120):
    """Shell out to `claude -p` and return (response, elapsed_seconds)."""
    t0 = time.monotonic()
    proc = subprocess.run(
        ["claude", "-p", prompt_text,
         "--system-prompt", system_prompt,
         "--model", model,
         "--output-format", "text"],
        capture_output=True, text=True, timeout=timeout,
    )
    elapsed = time.monotonic() - t0

    if proc.returncode != 0:
        raise RuntimeError(f"claude exited {proc.returncode}: {proc.stderr.strip()}")

    return proc.stdout.strip(), elapsed
