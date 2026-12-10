"""Harvest: mine this repo's Claude Code session logs for knowledge candidates.

Deterministic part (`candidates`) only finds candidates; an LLM judges them (`apply`).
Regex filters are noisy by design (lesson from the BI prototype): they are a pre-filter.
"""
import datetime
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import vault as V

CUES = re.compile(
    r"\b(no[,.!]|not that|wrong|actually|instead|always|never|don't|do not|stop|remember|"
    r"non[,.!]|pas ça|plutôt|toujours|jamais|faux|en fait|il faut|retiens)\b", re.I)
MAX_TEXT = 600
MAX_ITEMS = 40
# messages the harness writes in the user role, not the user
HARNESS = ("<", "This session is being continued", "Context handoff", "Continue where you left off")


def project_logs(root, home=None):
    """Session log files Claude Code wrote for the repo at `root`."""
    home = Path(home or Path.home())
    encoded = re.sub(r"[^A-Za-z0-9]", "-", str(Path(root).resolve()))
    return sorted((home / ".claude" / "projects" / encoded).glob("*.jsonl"))


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def clean(s):
    return V.EMAIL.sub("<email>", s.strip())[:MAX_TEXT]


def candidates(root, since=None, home=None):
    """{"sessions", "corrections": [...], "errors": [...]} from logs newer than `since` (ISO)."""
    corrections, errors, sessions = [], [], 0
    for log in project_logs(root, home):
        uses, used = {}, False
        for line in log.open(encoding="utf-8", errors="replace"):
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue  # truncated lines happen (e.g. output-cutting hooks)
            if since and (e.get("timestamp") or "") <= since:
                continue
            msg = e.get("message") or {}
            content = msg.get("content")
            if e.get("type") == "assistant" and isinstance(content, list):
                for b in content:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        uses[b.get("id")] = b
            if e.get("type") != "user":
                continue
            used = True
            if isinstance(content, list):
                for b in content:
                    if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("is_error"):
                        use = uses.get(b.get("tool_use_id"), {})
                        errors.append({"session": log.stem, "tool": use.get("name"),
                                       "input": clean(json.dumps(use.get("input", {}))),
                                       "error": clean(text_of(b.get("content")) or str(b.get("content")))})
            text = text_of(content)
            auto = e.get("isMeta") or e.get("isCompactSummary") or text.startswith(HARNESS)
            if text and not auto and CUES.search(text):
                corrections.append({"session": log.stem, "when": e.get("timestamp"), "text": clean(text)})
        sessions += used
    # newest first, capped: an LLM judges these and its prompt must stay small
    return {"sessions": sessions, "corrections": corrections[::-1][:MAX_ITEMS], "errors": errors[::-1][:MAX_ITEMS]}


PROMPT = """You maintain the knowledge base in knowledge/ (see knowledge/README.md). `kg` is `{kg}`.
Candidates mined from past Claude Code sessions in this repo are in {cands}.
Keep only what would help a future agent here: a correction or preference the user stated,
a decision, a fact about the project, or a dead end (a command or approach that failed, and the fix).
Drop ordinary requests, one-off errors, typos and anything about private people.
For each keeper: run `kg search` first; update the matching note if one exists
(for a `status: verified` note use `kg propose`), else `kg new` and write the body with [[wikilinks]].
New notes keep `status: auto`. At most 10 notes. Finish with `kg index` and `kg check`, fixing any problem."""


def open_pr(root):
    """Head branch of an open harvest PR, if any: last_harvest only reaches main when it merges."""
    if not shutil.which("gh"):
        return None  # apply() reports the missing tool
    r = subprocess.run(["gh", "pr", "list", "--state", "open", "--json", "headRefName",
                        "--jq", ".[].headRefName"], cwd=root, capture_output=True, text=True)
    return next((b for b in r.stdout.split() if b.startswith("harvest/")), None)


def apply(root, cands, kg_cmd):
    """In a temporary git worktree: LLM writes notes, then branch → commit → push → PR (no merge)."""
    for tool in ("git", "claude", "gh"):
        if not shutil.which(tool):
            raise SystemExit(f"harvest --apply needs `{tool}` on PATH")
    root = Path(root).resolve()
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M")
    branch = f"harvest/{stamp}"
    wt = Path(tempfile.mkdtemp(prefix="kg-harvest-"))
    run = lambda *a, cwd=wt: subprocess.run(a, cwd=cwd, check=True)  # noqa: E731
    run("git", "worktree", "add", "-b", branch, str(wt), cwd=root)
    try:
        cand_file = wt / "knowledge" / ".cache" / "harvest.json"
        cand_file.parent.mkdir(parents=True, exist_ok=True)
        cand_file.write_text(json.dumps(cands, indent=1))
        run("claude", "-p", PROMPT.format(cands=cand_file.relative_to(wt), kg=kg_cmd),
            "--allowedTools", f"Read Edit Write Bash({kg_cmd}:*) Bash(kg:*)")
        cfg = V.config(wt / "knowledge")
        cfg["last_harvest"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        V.save_config(wt / "knowledge", cfg)
        run("git", "add", "knowledge")
        run("git", "commit", "-m", f"harvest: knowledge from sessions ({stamp})")
        run("git", "push", "-u", "origin", branch)
        run("gh", "pr", "create", "--title", f"harvest: knowledge from sessions ({stamp})", "--body", "")
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=root)
    return branch
