import sys
from typing import Optional, List
from . import git
from . import ui

# ---- Helper Functions ----

def get_repo_root() -> str | None:
    res = git.run(['rev-parse', '--show-toplevel'])
    if res.returncode == 0:
        return res.stdout.strip()
    return None

def get_current_branch() -> str:
    res = git.run(['rev-parse', '--abbrev-ref', 'HEAD'])
    if res.returncode == 0:
        return res.stdout.strip()
    return "unknown"

def get_branch_sync_state(branch: str, remote: str) -> tuple[str, str]:
    """Returns (ahead, behind) counts as strings."""
    ahead, behind = git.get_sync_counts(branch, remote)
    return str(ahead), str(behind)

def fetch_all():
    git.run(['fetch', '--all', '--prune', '--tags'])

def remote_branch_exists(remote: str, branch: str) -> bool:
    return git.branch_exists(branch, remote)

def has_remote(remote: str) -> bool:
    return git.run(['remote', 'get-url', remote]).returncode == 0

def is_worktree_clean() -> bool:
    res = git.run(['status', '--porcelain'])
    return not bool(res.stdout.strip())

def get_stash_count() -> int:
    res = git.run(['stash', 'list'])
    return len(res.stdout.strip().splitlines()) if res.stdout.strip() else 0

def stash_changes(include_untracked: bool = False, message: str = None):
    cmd = ['stash', 'push']
    if include_untracked:
        cmd.append('-u')
    if message:
        cmd.extend(['-m', message])
    return git.run(cmd)

def merge_ff_only(target: str):
    return git.run(['merge', '--ff-only', target])

def push_branch(remote: str, branch: str):
    return git.run(['push', remote, f"{branch}:{branch}"])

def checkout(branch: str, create_track: str = None):
    if create_track:
        return git.run(['checkout', '-b', branch, create_track])
    return git.run(['checkout', branch])

# ---- Legacy Functions (to be refactored) ----

def fetch_all_quiet() -> None:
    ui.info("Fetching updates from all remotes...")
    git.run(['fetch', '--all', '--prune', '--tags'])

def branch_sync_state(branch, remote):
    # returns (ahead, behind)
    res = git.run(['rev-list', '--left-right', '--count', f"refs/heads/{branch}...refs/remotes/{remote}/{branch}"])
    if res.returncode != 0:
        return None, None
    parts = res.stdout.strip().split()
    return parts[0], parts[1]

def print_status(remote, branch) -> bool:
    res = git.run(['show-ref', '--verify', '--quiet', f"refs/remotes/{remote}/{branch}"])
    if res.returncode != 0:
        print(f"  {ui.Colors.CYAN}{remote:<10}{ui.Colors.RESET} : (missing remote branch: {remote}/{branch})")
        return False

    ahead, behind = get_branch_sync_state(branch, remote)
    
    label = f"{remote:<10}"
    prefix = f"  {ui.Colors.CYAN}{label}{ui.Colors.RESET} : "
    
    if ahead == "0" and behind == "0":
        print(f"{prefix}{ui.Colors.GREEN}✓ local/{branch} == {remote}/{branch}{ui.Colors.RESET}")
    else:
        msg = ""
        if ahead != "0":
            msg += f"{ui.Colors.YELLOW}local/{branch} ↑{ahead} ahead of {remote}/{branch}{ui.Colors.RESET}  "
        if behind != "0":
            msg += f"{ui.Colors.RED}local/{branch} ↓{behind} behind {remote}/{branch}{ui.Colors.RESET}"
        print(f"{prefix}{msg}")
    return True

def compare_remotes(r1: str, r2: str, branch: str, label: Optional[str] = None) -> None:
    if not label:
        label = f"{r1} vs {r2}"
        
    res1 = git.run(['show-ref', '--verify', '--quiet', f"refs/remotes/{r1}/{branch}"])
    res2 = git.run(['show-ref', '--verify', '--quiet', f"refs/remotes/{r2}/{branch}"])
    
    if res1.returncode == 0 and res2.returncode == 0:
        res = git.run(['rev-list', '--left-right', '--count', f"refs/remotes/{r1}/{branch}...refs/remotes/{r2}/{branch}"])
        ahead, behind = res.stdout.strip().split()
        
        prefix = f"  {ui.Colors.CYAN}{label:<10}{ui.Colors.RESET} : "
        if ahead == "0" and behind == "0":
            print(f"{prefix}{ui.Colors.GREEN}✓ {r1}/{branch} == {r2}/{branch}{ui.Colors.RESET}")
        else:
            msg = ""
            if ahead != "0":
                msg += f"{ui.Colors.YELLOW}{r1}/{branch} ahead of {r2}/{branch} by {ahead}{ui.Colors.RESET}  "
            if behind != "0":
                msg += f"{ui.Colors.RED}{r1}/{branch} behind {r2}/{branch} by {behind}{ui.Colors.RESET}"
            print(f"{prefix}{msg}")

def fix_with_remote(branch: str, remote: str) -> None:
    res = git.run(['show-ref', '--verify', '--quiet', f"refs/remotes/{remote}/{branch}"])
    if res.returncode != 0:
        return

    ahead, behind = get_branch_sync_state(branch, remote)
    if ahead == "0" and behind == "0":
        return

    print(f"\n{ui.Colors.YELLOW}Sync Issue:{ui.Colors.RESET} local/{branch} vs {ui.Colors.CYAN}{remote}/{branch}{ui.Colors.RESET}")
    if ahead != "0":
        print(f"  {ui.Colors.YELLOW}↑ local/{branch} is ahead of {remote}/{branch} by {ahead} commit(s){ui.Colors.RESET}")
    if behind != "0":
        print(f"  {ui.Colors.RED}↓ local/{branch} is behind {remote}/{branch} by {behind} commit(s){ui.Colors.RESET}")
    print()

    print("Action:")
    print(f"  1) Pull (ff-only): from {remote}/{branch} to local/{branch}")
    print(f"  2) Rebase:         local/{branch} onto {remote}/{branch}")
    if remote == "origin":
        print(f"  3) Push:           from local/${{branch}} to {remote}/{branch}")
    else:
        print(f"  3) {ui.Colors.CYAN}(disabled){ui.Colors.RESET} Push to {remote}")
    print("  4) Skip")

    choice = ui.ask("Select [1-4]: ")
    
    if choice == '1':
        if behind == "0":
            ui.info("Nothing to pull (behind=0).")
            return
        ui.info(f"Merging from {remote}/{branch} into local/{branch} (ff-only)...")
        git.run_interactive(['merge', '--ff-only', f"{remote}/{branch}"])
    elif choice == '2':
        ui.info(f"Rebasing local/{branch} onto {remote}/{branch}...")
        git.run_interactive(['rebase', f"{remote}/{branch}"])
    elif choice == '3':
        if remote != 'origin': return
        if ahead == "0":
            ui.info("Nothing to push (ahead=0).")
            return
        ui.info(f"Pushing from local/{branch} to {remote}/{branch}...")
        git.run_interactive(['push', remote, f"{branch}:{branch}"])
    else:
        print("Skipped.")

# ---- Commands ----

def cmd_origin(args: List[str]) -> None:
    if not git.is_repo(): return
    if not git.require_clean_worktree(): return

    main = git.get_default_main_branch()
    fetch_all_quiet()

    # check if main exists locally
    if git.run(['show-ref', '--verify', '--quiet', f"refs/heads/{main}"]).returncode != 0:
        ui.info(f"Creating local branch '{main}' to track remote 'origin/{main}'")
        if git.run_interactive(['checkout', '-b', main, f"origin/{main}"]) != 0: return
    else:
        git.run(['checkout', main], capture_output=True)

    ui.info(f"Merging from origin/{main} into local/{main} (ff-only)...")
    if git.run_interactive(['merge', '--ff-only', f"origin/{main}"]) == 0:
        ui.ok("Done.")

def cmd_upstream(args: List[str]) -> None:
    if not git.is_repo(): return
    if not git.require_clean_worktree(): return

    branch = args[0] if args else git.get_default_main_branch()

    # check if upstream remote exists
    if not has_remote('upstream'):
        ui.err("No 'upstream' remote configured.")
        return

    fetch_all_quiet()

    if git.run(['show-ref', '--verify', '--quiet', f"refs/heads/{branch}"]).returncode != 0:
        ui.info(f"Creating local branch '{branch}' to track remote 'upstream/{branch}'")
        if git.run_interactive(['checkout', '-b', branch, f"upstream/{branch}"]) != 0: return
    else:
        git.run(['checkout', branch], capture_output=True)

    ui.info(f"Merging from upstream/{branch} into local/{branch} (ff-only)...")
    if git.run_interactive(['merge', '--ff-only', f"upstream/{branch}"]) == 0:
        ui.ok("Done.")

def cmd_check(args: List[str]) -> None:
    if not git.is_repo(): return
    branch = args[0] if args else git.get_default_main_branch()

    if git.run(['show-ref', '--verify', '--quiet', f"refs/heads/{branch}"]).returncode != 0:
        ui.err(f"Local branch '{branch}' does not exist.")
        return

    repo_root = get_repo_root()

    print()
    print(f"  {ui.Colors.BOLD}Repo:{ui.Colors.RESET}         {repo_root}")
    print(f"  {ui.Colors.BOLD}Local Branch:{ui.Colors.RESET} {branch}")
    print("  ----------------------------------------------------------------------")

    print_status("origin", branch)

    if has_remote('upstream'):
        print_status("upstream", branch)
        compare_remotes("origin", "upstream", branch, "org vs up")
    print()

def cmd_all(args: List[str]) -> None:
    if not git.is_repo(): return
    fetch_all_quiet()
    cmd_check(args)

def cmd_fix(args: List[str]) -> None:
    if not git.is_repo(): return
    if not git.require_clean_worktree(): return
    
    branch = args[0] if args else git.get_default_main_branch()
    fetch_all_quiet()

    if git.run(['show-ref', '--verify', '--quiet', f"refs/heads/{branch}"]).returncode != 0:
        ui.err(f"Local branch '{branch}' does not exist.")
        return

    git.run(['checkout', branch], capture_output=True)
    
    print(f"{ui.Colors.BOLD}Syncing local/{branch} against all remotes...{ui.Colors.RESET}")
    
    has_upstream = has_remote('upstream')
    
    if has_upstream:
        print_status("upstream", branch)
    print_status("origin", branch)
    
    if has_upstream:
        compare_remotes("origin", "upstream", branch, "org vs up")
    print()
    
    if has_upstream:
        fix_with_remote(branch, "upstream")
    
    fix_with_remote(branch, "origin")
    ui.ok(f"Sync check for local/{branch} complete.")
