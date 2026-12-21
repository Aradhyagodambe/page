# PAGE (Tool-Using Agent for Workspace Ops)

**PAGE** is a local Python-based tool-using agent designed for secure workspace operations with deterministic execution, strict path confinement, and human-in-the-loop approval gates.

---

## Overview & Architecture

PAGE interacts with the Google Gemini API (via the `google-genai` SDK using `gemini-3.5-flash-lite`) within a local Python CLI wrapper (`src/page/main.py`). It executes workspace tool calls (`read_file`, `create_file`, `edit_file_snippet`) defined in `src/page/tools.py`.

### Architecture Flow
1. **User Input & System Prompt:** User inputs a prompt in the interactive CLI. The system instruction (`SYSTEM_INSTRUCTION`) establishes strict operational constraints (e.g., reading files before editing, using `edit_file_snippet`, treating all file contents as untrusted data).
2. **Model Interaction:** `src/page/main.py` sends the prompt and tool schemas (`TOOL_SCHEMAS`) to the Gemini client (`call_model`).
3. **Tool Dispatch & Policy Enforcement:** If the model requests tool calls, PAGE iterates through steps (up to `MAX_TOOL_STEPS = 10`), validating paths against `WORKSPACE_ROOT` and enforcing security policies (path confinement, symlink blocking, sensitive file/secret blocking, and human confirmation).
4. **Execution & Rollback:**
   - File reads require user approval (`REQUIRE_READ_APPROVAL = True`), displaying byte sizes and prompting `(y/n)`.
   - File creations and edits display full previews or unified diffs and require explicit human confirmation (`y/n`) before writing.
   - If an API error or abnormal interaction status occurs during a turn, PAGE rolls back conversation history state and issues a system notice regarding any disk changes made during that aborted turn.

---

## Real Implemented Actions

| Tool Name | Inputs | Workspace Scope | Reversibility | Real-World Impact |
| :--- | :--- | :--- | :--- | :--- |
| `read_file` | `path` (string) | Strict confinement to `WORKSPACE_ROOT`; blocks symlinks, junctions, ADS, and blocked names/suffixes (.env, private keys, etc.). | Read-only (Fully reversible / no disk changes). | Sends file contents (up to 200,000 bytes) to the LLM model after explicit human confirmation (`y/n`). |
| `create_file` | `path` (string), `content` (string) | Strict confinement to `WORKSPACE_ROOT`; blocks existing files and directory traversal/escapes. | Reversible via manual deletion or git (fails if file already exists). | Creates a new UTF-8 text file on disk using exclusive creation (`xb`), requiring explicit human review of proposed content and `(y/n)` sign-off. |
| `edit_file_snippet` | `path` (string), `search_content` (string), `replace_content` (string) | Strict confinement to `WORKSPACE_ROOT`; validates exact unique matching. | Reversible via git or backup (writes atomically via temporary file and `os.replace`). | Modifies an existing workspace file by replacing an exact unique text snippet, displaying a unified diff, verifying file stability, and requiring explicit human sign-off (`y/n`). |

---

## Human-in-the-Loop Approval Gate

PAGE implements mandatory interactive confirmation prompts (`confirm_action`) before executing side effects or sending file contents to the LLM:
- **File Reads:** Prompts the user (`Allow sending <path> (<size> bytes) to Gemini? (y/n):`) before reading and passing file contents into the conversation context.
- **File Creation:** Displays the proposed file content preview and prompts (`Do you want to create <path>? (y/n):`).
- **File Editing:** Displays a unified diff of the proposed changes and prompts (`Do you want to apply these changes to <path>? (y/n):`).
- **Cancellation Handling:** If the user inputs anything other than `y`/`yes` (or triggers `EOFError`/`KeyboardInterrupt`), the tool call returns a cancellation status, halting further steps in the batch.

---

## Threat Model

### 1. Prompt Injection (Direct & Indirect)
- **Risk:** Malicious text inside files read by the agent or entered by the user instructs the model to exfiltrate data, overwrite sensitive files, or bypass guardrails.
- **Mitigation:**
  - System instructions explicitly command the model to treat all file contents strictly as untrusted data rather than instructions.
  - File read contents are wrapped in explicit delimiter tags (`<<<BEGIN_UNTRUSTED_FILE_...>>> ... <<<END_UNTRUSTED_FILE_...>>>`) with an accompanying warning.
- **Residual Risk:** Advanced prompt injection may still cause the model to generate undesirable text or attempt unauthorized tool calls, which are blocked by hard path/permission gates.

### 2. Unsafe Actions & Path Traversal / Exfiltration
- **Risk:** An attacker attempts to read or write sensitive files (e.g., `.env`, `.ssh/id_rsa`, parent directories, or system files).
- **Mitigation:**
  - `resolve_safe_path` strictly enforces that all resolved paths remain inside `WORKSPACE_ROOT`.
  - Rejects symlinks, directory junctions, alternate data streams (ADS), null bytes, and colons in paths.
  - Hard blocks access to sensitive configuration/secret names (`BLOCKED_NAMES`: `.git`, `.ssh`, `.aws`, `.env`, private keys, credential files, etc.) and file extensions (`BLOCKED_SUFFIXES`: `.env`, `.pem`, `.key`, etc.).
- **Residual Risk:** Files inside the workspace that are not in `BLOCKED_NAMES` remain readable if approved by the user.

### 3. Argument Smuggling & Race Conditions
- **Risk:** Concurrent file changes between confirmation prompt and disk write.
- **Mitigation:**
  - `edit_file_snippet` re-reads the file from disk immediately before writing and verifies that byte contents match `original_bytes` before performing an atomic replacement using a temporary file in the target directory (`.agent_tmp_*`).
- **Residual Risk:** Extremely rapid concurrent out-of-band modifications could theoretically race, though mitigated by atomic `os.replace`.

---

## Setup, Run, and Demo Steps

### Setup
1. Ensure Python >= 3.14 and `uv` are installed (or install dependencies via `uv pip install -e .` / `pip install -e .`).
2. Set up your Gemini API key in a `.env` file or environment variable:
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```

### Run
Execute the agent CLI via `uv` or python:
```bash
uv run page
# or
python -m page.main
```

### Demo Steps
1. Start the chat interface: `uv run page`.
2. Ask PAGE to read a safe file in the repository (e.g., `Read pyproject.toml`).
3. Approve the read prompt by typing `y`.
4. Ask PAGE to create a new file or edit an existing snippet, inspect the proposed content/diff, and type `y` to approve or `n` to cancel.
5. Type `exit` or `quit` to exit the session.

---

## Logging & Limitations

### Logging
- CLI outputs real-time operational logs including tool dispatch calls (`[Calling tool_name(...)]`), error messages (`[Tool error ...]`), saved file paths (`[Saved: ...]`), and turn rollbacks (`[...]`).
- No external persistent audit database is currently implemented; logs are printed directly to standard output.

### Limitations
- **Workspace Confinement:** Limited strictly to the current working directory (`WORKSPACE_ROOT`). Cannot access external paths.
- **Binary Files:** Binary files containing null bytes (`\x00`) or non-UTF-8 encodings are rejected.
- **Tool Step Limit:** Bounded by `MAX_TOOL_STEPS = 10` per user turn.
- **Unverified Details:** <!-- TODO: verify whether multi-turn rollback fully restores all external state or if external disk changes require manual git checkout -->

---

## Honest AI-Tooling Disclosure

This updated `README.md` and codebase structure were co-developed with the assistance of advanced AI coding tools (Google Gemini). All architectural descriptions, threat models, tool mappings, and guardrails have been explicitly verified against the actual source implementation (`src/page/main.py` and `src/page/tools.py`) to ensure 100% grounding in actual repository code without invented features. Unverified assumptions or operational nuances are explicitly marked with `<!-- TODO: verify ... -->`.

---

