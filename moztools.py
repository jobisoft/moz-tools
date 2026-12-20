"""Code shared by the moz-tools scripts."""

import os
import re
import select
import shutil
import subprocess
import sys
import termios
import tty
from pathlib import Path


class Abort(Exception):
    """An error which ends the tool with a message and exit code 1."""


def say(msg=""):
    print(msg, flush=True)


def run(main):
    """Run a tool's main(argv) and turn errors into messages and exit codes."""
    prog = Path(sys.argv[0]).name
    try:
        sys.exit(main(sys.argv[1:]))
    except BrokenPipeError:
        # output piped into e.g. head, which exited early
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(1)
    except (Abort, OSError) as e:  # OSError: a file which cannot be read or written
        print(f"{prog}: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)


def find_root():
    """The Firefox root: the closest ancestor with mach, moz.configure and
    python/mozbuild. comm/ has none of them, so it resolves to its parent."""
    d = Path(os.getcwd()).resolve()
    for p in (d, *d.parents):
        if (
            (p / "mach").is_file()
            and (p / "moz.configure").is_file()
            and (p / "python" / "mozbuild").is_dir()
        ):
            return p
    raise Abort(f"not inside a Firefox or comm repository: {os.getcwd()}")


def mozconfig_path(root):
    """The mozconfig mach uses: $MOZCONFIG if set (a relative path is relative
    to the Firefox root), else <root>/mozconfig."""
    return root / (os.environ.get("MOZCONFIG") or "mozconfig")


# --- git -------------------------------------------------------------------


class Git:
    """git in one repo. core.fsmonitor=false: the repos have a watchman hook
    installed which is missing on this machine."""

    def __init__(self, repo):
        self.repo = Path(repo)

    def cmd(self, *args):
        return ["git", "-C", str(self.repo), "-c", "core.fsmonitor=false", *args]

    def run(self, *args, check=True):
        p = subprocess.run(self.cmd(*args), capture_output=True, text=True)
        if check and p.returncode != 0:
            raise Abort(f"git {' '.join(args)} in {self.repo} failed: {p.stderr.strip()}")
        return p

    def live(self, *args):
        """Run with the output going straight to the terminal (progress)."""
        if subprocess.run(self.cmd(*args)).returncode != 0:
            raise Abort(f"git {' '.join(args)} in {self.repo} failed")

    def out(self, *args):
        return self.run(*args).stdout.strip()

    def ok(self, *args):
        return self.run(*args, check=False).returncode == 0

    def branch(self):
        """The checked out branch, or None for a detached HEAD."""
        p = self.run("symbolic-ref", "-q", "--short", "HEAD", check=False)
        return p.stdout.strip() if p.returncode == 0 else None

    def subject(self, rev):
        return self.out("log", "-1", "--format=%h %s", rev)[:72]

    def main_worktree(self):
        """The original checkout: the worktree owning the shared .git."""
        common = Path(self.out("rev-parse", "--path-format=absolute", "--git-common-dir"))
        return common.parent

    def worktrees(self):
        """All worktrees as dicts with path, branch (or None) and prunable."""
        result, cur = [], None
        for line in self.out("worktree", "list", "--porcelain").splitlines():
            key, _, value = line.partition(" ")
            if key == "worktree":
                cur = {"path": Path(value), "branch": None, "prunable": False}
                result.append(cur)
            elif key == "branch":
                cur["branch"] = value.removeprefix("refs/heads/")
            elif key == "prunable":
                cur["prunable"] = True
        return result

    def forget_worktree(self, path):
        """Make git forget a worktree whose folder is gone, and only that one
        (git worktree prune would forget all of them, also those on a drive
        which is just not mounted)."""
        common = Path(self.out("rev-parse", "--path-format=absolute", "--git-common-dir"))
        for gitdir in (common / "worktrees").glob("*/gitdir"):
            if Path(gitdir.read_text().strip()).parent == path:
                shutil.rmtree(gitdir.parent)


def base_branch(git, rev="HEAD"):
    """The upstream branch the work at rev is based on, and its base commit,
    read from the history: below the local commits lies the base commit, the
    newest commit also on an origin branch. Of the branches containing it, the
    first in the order main, beta, release, esrNNN (newest first) is the one
    it was made on, the later ones only inherited it. (None, None) if there
    is no common history."""
    branches = [b for b in ("main", "beta", "release") if git.ok("show-ref", "-q", "--verify", f"refs/remotes/origin/{b}")]
    esrs = git.out("for-each-ref", "--format=%(refname:lstrip=3)", "refs/remotes/origin/esr*").split()
    branches += sorted(esrs, key=lambda b: int(re.sub(r"\D", "", b) or 0), reverse=True)
    base = None
    for b in branches:
        p = git.run("merge-base", rev, f"origin/{b}", check=False)
        if p.returncode != 0:
            continue
        mb = p.stdout.strip()
        if base is None or git.ok("merge-base", "--is-ancestor", base, mb):
            base = mb
    if base is not None:
        for b in branches:
            if git.ok("merge-base", "--is-ancestor", base, f"origin/{b}"):
                return b, base
    return None, None


# --- input -----------------------------------------------------------------


def ask(question, default):
    """A yes/no question. Enter takes the default."""
    hint = "[Y/n]" if default else "[y/N]"
    try:
        answer = input(f"{question} {hint} ").strip().lower()
    except EOFError:
        say()
        return default
    if not answer:
        return default
    return answer in ("y", "yes", "j", "ja")


def read_key(fd):
    """One key press. Special keys (arrows, F-keys, ...) send ESC followed by
    more bytes right away: those are swallowed and reported as None, only a
    lone ESC is returned as ESC."""
    ch = os.read(fd, 1)
    if not ch:
        return ""
    if ch == b"\x1b":
        if select.select([fd], [], [], 0.05)[0]:
            os.read(fd, 8)
            return None
        return "\x1b"
    return ch.decode(errors="replace")


def choose(last):
    """Read a menu number 1..last, or None if aborted (ESC)."""
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd) if os.isatty(fd) else None
    num = ""
    try:
        if old:
            tty.setcbreak(fd)
        while True:
            ch = read_key(fd)
            if ch is None:
                continue
            if ch == "" and num:
                break  # end of piped input counts as Enter
            if ch in ("\x1b", ""):
                say()
                return None
            if ch in ("\n", "\r"):
                if num:
                    break
            elif ch.isdigit():
                num += ch
                print(ch, end="", flush=True)
                # stop early once no further digit could still be a valid number
                if int(num) * 10 > last:
                    break
            elif ch in ("\x7f", "\b") and num:
                num = num[:-1]
                print("\b \b", end="", flush=True)
    finally:
        if old:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
    say()
    if not 1 <= int(num) <= last:
        raise Abort(f"invalid selection: {num}")
    return int(num)
