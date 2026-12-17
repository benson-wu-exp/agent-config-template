#!/usr/bin/env python3
"""Deploy the hand-written agent config in this repo to where Claude Code and Codex read it.

  ./deploy.py check                    show the state of every target (default); exit 1 if any needs attention
  ./deploy.py apply                    write copies and create links
  ./deploy.py apply --force PATH ...   also overwrite these existing files; the old version goes to .backup/
"""
import argparse, difflib, hashlib, json, os, shutil, sys, time
from pathlib import Path

HOME = Path.home()
REPO = Path(__file__).resolve().parent
STATE = REPO / ".deploy-state.json"
BACKUP = REPO / ".backup"

# Target file -> repo sources, concatenated in order.
# These are copies, not symlinks: Claude Code only loads rules without `paths` through a symlink that
# leaves the project, and Cowork skips a symlinked ~/.claude/CLAUDE.md and imports outside the project.
COPIES = {
    HOME / ".claude/CLAUDE.md": ["instructions/shared.md", "instructions/claude.md"],
    HOME / ".codex/AGENTS.md": ["instructions/shared.md"],
    HOME / ".claude/agents/reader-check.md": ["claude/agents/reader-check.md"],
    # Personal files inside a work repo. Keep them out of that repo's git (.git/info/exclude).
    # HOME / "code/my-app/AGENTS.md": ["repo-local/my-app/AGENTS.md"],
}

# Skill entry -> repo folder. One line per tool that should see the skill.
LINKS = {
    HOME / ".claude/skills/wait-what": "skills/wait-what",
    # HOME / ".claude/skills/my-skill": "skills/my-skill",
    # HOME / ".codex/skills/my-skill": "skills/my-skill",
}


def show(path):
    path = Path(path)
    return f"~/{path.relative_to(HOME).as_posix()}" if HOME in path.parents else str(path)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def generated(sources):
    return "\n".join((REPO / s).read_text(encoding="utf-8").rstrip("\n") + "\n" for s in sources).encode("utf-8")


def missing_root(target):
    """The top folder under home (~/.codex, ~/code) when it does not exist: that tool or project is not here."""
    if HOME not in target.parents:
        return None
    root = HOME / target.relative_to(HOME).parts[0]
    return None if root.is_dir() else root


def copy_status(target, want, state):
    root = missing_root(target)
    if root:
        return "skipped", f"{show(root)} does not exist"
    if target.is_symlink():
        return "conflict", "is a symlink; this script only writes regular files"
    if not target.exists():
        return "missing", ""
    if not target.is_file():
        return "conflict", "a folder is in the way"
    have = target.read_bytes()
    if have == want:
        return "ok", ""
    if str(target) not in state:
        return "existing", "was here before this repo; move what you want to keep into the source, then --force"
    if state[str(target)] == sha(have):
        return "outdated", "source changed since the last deploy"
    return "edited", "changed outside this repo; move the change into the source, then --force"


def link_status(target, source):
    root = missing_root(target)
    if root:
        return "skipped", f"{show(root)} does not exist"
    if not source.is_dir():
        return "conflict", f"source folder {show(source)} does not exist"
    if target.is_symlink():
        dest = os.readlink(target)
        return ("ok", "") if dest == str(source) else ("conflict", f"links to {dest}")
    if target.exists():
        return "conflict", "a real file or folder is in the way"
    return "missing", ""


def diff(target, want):
    old = target.read_text(encoding="utf-8", errors="replace").splitlines()
    new = want.decode("utf-8").splitlines()
    for line in difflib.unified_diff(old, new, "deployed", "from repo", n=1, lineterm=""):
        print("    " + line)


def back_up(target, stamp):
    rel = target.relative_to(HOME) if HOME in target.parents else Path(*target.parts[1:])
    saved = BACKUP / stamp / rel
    saved.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(target, saved)
    return saved


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", default="check", choices=["check", "apply"])
    ap.add_argument("--force", nargs="+", default=[], metavar="PATH")
    args = ap.parse_args()
    applying = args.command == "apply"
    if args.force and not applying:
        sys.exit("--force only works with apply")
    forced = {Path(p).expanduser().resolve() for p in args.force}
    unknown = forced - {t.resolve() for t in COPIES}
    if unknown:
        sys.exit("--force only takes copy targets, got: " + ", ".join(show(p) for p in sorted(unknown)))
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    stamp = time.strftime("%Y%m%d-%H%M%S")
    problems = 0

    def report(status, target, note=""):
        print(f"{status:9} {show(target)}" + (f"  ({note})" if note else ""))

    for target, sources in COPIES.items():
        want = generated(sources)
        status, note = copy_status(target, want, state)
        replacing = status in ("existing", "edited") and target.resolve() in forced
        if applying and (status in ("missing", "outdated") or replacing):
            note = f"old version saved to {show(back_up(target, stamp))}" if replacing else ""
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_name(target.name + ".deploy-tmp")
            tmp.write_bytes(want)
            os.replace(tmp, target)
            status = "written"
        if status in ("ok", "written"):
            state[str(target)] = sha(want)
        elif status != "skipped":
            problems += 1
        report(status, target, note)
        if status in ("existing", "edited", "outdated"):
            diff(target, want)

    for target, rel in LINKS.items():
        status, note = link_status(target, REPO / rel)
        if applying and status == "missing":
            target.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(REPO / rel, target, target_is_directory=True)
            status = "linked"
        if status not in ("ok", "linked", "skipped"):
            problems += 1
        report(status, target, note)

    STATE.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
