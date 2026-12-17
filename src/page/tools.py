import difflib
from pathlib import Path

WORKSPACE_ROOT = Path.cwd().resolve()


def resolve_safe_path(user_path: str) -> Path:
    target = (WORKSPACE_ROOT / user_path).resolve()
    rel = target.relative_to(WORKSPACE_ROOT)
    if target == WORKSPACE_ROOT:
        raise ValueError("Path must point to a file inside the workspace.")
    if any(p.lower() == ".git" or p.lower().startswith(".env") for p in rel.parts):
        raise ValueError("Access to .git and .env files is blocked.")
    return target


def confirm(prompt: str) -> bool:
    try:
        return input(prompt).strip().lower() in ("y", "yes")
    except EOFError, KeyboardInterrupt:
        return False


def read_file(path: str) -> str:
    target = resolve_safe_path(path)
    if not target.is_file():
        return f"Error: File not found: {path}"
    return target.read_text(encoding="utf-8")


def create_file(path: str, content: str) -> str:
    target = resolve_safe_path(path)
    if target.exists():
        return f"Error: File already exists: {path}"

    rel = target.relative_to(WORKSPACE_ROOT).as_posix()
    print(f"\n--- Create {rel} ---\n{content}\n---")
    if not confirm(f"Create {rel}? (y/n): "):
        return "User cancelled file creation."

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Created {rel}"


def edit_file_snippet(path: str, search_content: str, replace_content: str) -> str:
    if not search_content:
        return "Error: search_content cannot be empty."

    target = resolve_safe_path(path)
    if not target.is_file():
        return f"Error: File not found: {path}"

    original = target.read_text(encoding="utf-8")
    if search_content not in original:
        return f"Error: search_content not found in {path}."
    if original.count(search_content) > 1:
        return f"Error: search_content matched more than once in {path}."

    updated = original.replace(search_content, replace_content, 1)
    rel = target.relative_to(WORKSPACE_ROOT).as_posix()
    diff = "".join(
        difflib.unified_diff(
            original.splitlines(keepends=True),
            updated.splitlines(keepends=True),
            fromfile=f"a/{rel}",
            tofile=f"b/{rel}",
        )
    )
    print(f"\n--- Edit {rel} ---\n{diff}\n---")
    if not confirm(f"Apply edit to {rel}? (y/n): "):
        return "User cancelled file edit."

    target.write_text(updated, encoding="utf-8")
    return f"Edited {rel}"


TOOL_SCHEMAS = [
    {
        "type": "function",
        "name": "read_file",
        "description": "Read a UTF-8 text file inside the workspace.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path to read"},
            },
            "required": ["path"],
        },
    },
    {
        "type": "function",
        "name": "create_file",
        "description": "Create a new UTF-8 text file inside the workspace.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path to create"},
                "content": {"type": "string", "description": "File content"},
            },
            "required": ["path", "content"],
        },
    },
    {
        "type": "function",
        "name": "edit_file_snippet",
        "description": "Replace an exact unique snippet in an existing file.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path to edit"},
                "search_content": {
                    "type": "string",
                    "description": "Exact text to find",
                },
                "replace_content": {
                    "type": "string",
                    "description": "Replacement text",
                },
            },
            "required": ["path", "search_content", "replace_content"],
        },
    },
]

TOOLS = {
    "read_file": read_file,
    "create_file": create_file,
    "edit_file_snippet": edit_file_snippet,
}


def dispatch_tool(name: str, args: dict | None = None) -> str:
    func = TOOLS.get(name)
    if func is None:
        return f"Error: Unknown tool '{name}'."
    try:
        return func(**(args or {}))
    except Exception as e:
        return f"Error in {name}: {e}"
