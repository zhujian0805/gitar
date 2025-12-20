from typing import Tuple, Optional, Dict, List
from . import git

def get_repo_root() -> Optional[str]:
    res = git.run(['rev-parse', '--show-toplevel'])
    if res.returncode == 0:
        return res.stdout.strip()
    return None

def get_current_branch() -> str:
    res = git.run(['rev-parse', '--abbrev-ref', 'HEAD'])
    if res.returncode == 0:
        return res.stdout.strip()
    return "unknown"

def get_branch_sync_state(branch: str, remote: str) -> Tuple[str, str]:
    """Returns (ahead, behind) counts as strings."""
    res = git.run(['rev-list', '--left-right', '--count', f"refs/heads/{branch}...refs/remotes/{remote}/{branch}"])
    if res.returncode != 0:
        return "0", "0"
    parts = res.stdout.strip().split()
    if len(parts) >= 2:
        return parts[0], parts[1]
    return "0", "0"

def fetch_all():
    git.run(['fetch', '--all', '--prune', '--tags'])

def remote_branch_exists(remote: str, branch: str) -> bool:
    return git.run(['show-ref', '--verify', '--quiet', f"refs/remotes/{remote}/{branch}"]).returncode == 0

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