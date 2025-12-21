import subprocess
import sys
from typing import Optional, Tuple
from . import ui

class GitError(Exception):
    """Raised when a git operation fails."""
    pass

class GitCommandError(GitError):
    """Raised when a git command returns a non-zero exit code."""
    def __init__(self, command: list[str], returncode: int, stderr: str = ""):
        self.command = command
        self.returncode = returncode
        self.stderr = stderr
        super().__init__(f"Git command failed: {' '.join(command)} (exit code: {returncode})")

def run(args, capture_output=True, check=False) -> subprocess.CompletedProcess | subprocess.CalledProcessError:
    """Run a git command."""
    try:
        result = subprocess.run(
            ['git'] + args,
            capture_output=capture_output,
            text=True,
            check=check
        )
        return result
    except subprocess.CalledProcessError as e:
        if check:
            raise
        return e

def run_interactive(args) -> int:
    """Run a git command interacting with the user (std handles)."""
    return subprocess.run(['git'] + args).returncode

def is_repo() -> bool:
    return run(['rev-parse', '--is-inside-work-tree'], check=False).returncode == 0

def get_config(key: str) -> Optional[str]:
    res = run(['config', '--get', key], check=False)
    if res.returncode == 0:
        return res.stdout.strip()
    return None

def get_default_main_branch() -> str:
    # Try origin/HEAD
    res = run(['symbolic-ref', '-q', '--short', 'refs/remotes/origin/HEAD'])
    if res.returncode == 0 and res.stdout.strip():
        return res.stdout.strip().replace('origin/', '', 1)

    # Try main
    if run(['show-ref', '--verify', '--quiet', 'refs/heads/main']).returncode == 0:
        return 'main'

    # Try master
    if run(['show-ref', '--verify', '--quiet', 'refs/heads/master']).returncode == 0:
        return 'master'

    return 'main'

# ---- Helper Functions ----

def ref_exists(ref: str) -> bool:
    """Check if a git reference exists."""
    return run(['show-ref', '--verify', '--quiet', ref]).returncode == 0

def branch_exists(branch: str, remote: Optional[str] = None) -> bool:
    """Check if a branch exists locally or on a remote."""
    if remote:
        return ref_exists(f"refs/remotes/{remote}/{branch}")
    return ref_exists(f"refs/heads/{branch}")

def get_sync_counts(local: str, remote: str) -> Tuple[int, int]:
    """Get ahead/behind counts between local and remote branches.

    Returns:
        Tuple of (ahead_count, behind_count)
    """
    res = run(['rev-list', '--left-right', '--count', f"refs/heads/{local}...refs/remotes/{remote}/{local}"])
    if res.returncode != 0:
        return 0, 0
    parts = res.stdout.strip().split()
    if len(parts) >= 2:
        return int(parts[0]), int(parts[1])
    return 0, 0

def get_stash_count() -> int:
    """Get the number of stashed changes."""
    res = run(['stash', 'list'])
    return len(res.stdout.strip().splitlines()) if res.stdout.strip() else 0

def require_clean_worktree() -> bool:
    """Ensure the working tree is clean, offering interactive cleanup options if needed."""
    # Check initial status
    status_result = run(['status', '--porcelain'])
    if not status_result.stdout.strip():
        return True

    ui.warn("Working tree not clean.")
    run_interactive(['status', '--short'])
    print()

    # Get stash count for menu options
    stash_count = get_stash_count()

    if stash_count > 0:
        print(f"{ui.Colors.CYAN}Existing Stashes: {stash_count}{ui.Colors.RESET}")

    # Interactive cleanup loop
    while True:
        display_worktree_options(stash_count)

        choice = ui.ask("Choice: ")

        if choice == '1':
            if handle_stash_option(include_untracked=False):
                break
        elif choice == '2':
            if handle_stash_option(include_untracked=True):
                break
        elif choice == '3':
            if handle_commit_option():
                break
        elif choice == '4':
            if handle_reset_option():
                break
        elif stash_count > 0 and choice == '5':
            _manage_stashes()
            # Re-evaluate stash count after management
            stash_count = get_stash_count()
            if stash_count == 0:
                print(f"{ui.Colors.CYAN}No stashes left.{ui.Colors.RESET}")
            print()
        elif choice == ('6' if stash_count > 0 else '5'):
            return False
        else:
            print("Invalid choice.")

    # Final validation
    return validate_final_state()


def display_worktree_options(stash_count: int) -> None:
    """Display the interactive menu options for cleaning the worktree."""
    print("Select action:")
    print("  1) Stash (tracked changes only) & continue")
    print("  2) Stash ALL (including untracked) & continue")
    print("  3) Commit all changes & continue")
    print("  4) Discard ALL changes (RESET --HARD) & continue")

    if stash_count > 0:
        print("  5) Manage Stashes (List/Drop)")
        print("  6) Quit")
    else:
        print("  5) Quit")


def handle_stash_option(include_untracked: bool) -> bool:
    """Handle stashing changes. Returns True if successful."""
    if include_untracked:
        ui.info("Stashing all changes (including untracked)...")
        message = f"gitar-stash-all-{int(__import__('time').time())}"
        run(['stash', 'push', '-u', '-m', message], capture_output=False)
    else:
        ui.info("Stashing tracked changes...")
        message = f"gitar-stash-{int(__import__('time').time())}"
        run(['stash', 'push', '-m', message], capture_output=False)
    return True


def handle_commit_option() -> bool:
    """Handle committing all changes. Returns True if successful."""
    ui.info("Committing all changes...")
    run(['add', '.'])
    msg = ui.ask("Commit message: ")
    if not msg:
        ui.warn("Aborted commit (empty message).")
        return False
    return run_interactive(['commit', '-m', msg]) == 0


def handle_reset_option() -> bool:
    """Handle hard reset. Returns True if successful."""
    ui.warn("This will PERMANENTLY ERASE all local changes (tracked & untracked).")
    sure = ui.ask("Are you absolutely sure? [y/N] ")
    if sure.lower() == 'y':
        run(['reset', '--hard', 'HEAD'])
        run(['clean', '-fd'])
        return True
    return False


def validate_final_state() -> bool:
    """Validate that the worktree is clean after cleanup operations."""
    res = run(['status', '--porcelain'])
    if res.stdout.strip():
        ui.warn("Working tree still dirty (likely untracked files).")
        confirm = ui.ask("Proceed anyway? [y/N] ")
        if confirm.lower() != 'y':
            return False
    else:
        ui.info("Stashed. Remember to 'git stash pop' when done.")

    return True

def _manage_stashes() -> None:
    print("\ncommands: drop N (e.g., drop 0), list, back")
    run_interactive(['stash', 'list'])
    
    while True:
        cmd_str = ui.ask("stash> ").strip()
        if not cmd_str:
            continue
            
        parts = cmd_str.split()
        cmd = parts[0]
        arg = parts[1] if len(parts) > 1 else None

        if cmd == 'drop':
            if arg is not None:
                if run(['stash', 'drop', f"stash@{{{arg}}}"], capture_output=False).returncode == 0:
                     # check if any left
                     if not run(['stash', 'list']).stdout.strip():
                         break
            else:
                print("Usage: drop <index>")
        elif cmd == 'list':
            run_interactive(['stash', 'list'])
        elif cmd in ['back', 'q', 'quit', 'exit']:
            break
        else:
            print("Unknown command. Try: drop N, list, back")
