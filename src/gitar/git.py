import subprocess
import sys
from . import ui

def run(args, capture_output=True, check=False):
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

def run_interactive(args):
    """Run a git command interacting with the user (std handles)."""
    return subprocess.run(['git'] + args).returncode

def is_repo():
    return run(['rev-parse', '--is-inside-work-tree'], check=False).returncode == 0

def get_default_main_branch():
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

def require_clean_worktree():
    res = run(['status', '--porcelain'])
    if not res.stdout.strip():
        return True

    ui.warn("Working tree not clean.")
    run_interactive(['status', '--short'])
    print()

    # Check stash count
    stash_list = run(['stash', 'list']).stdout.strip().splitlines()
    stash_count = len([x for x in stash_list if x])
    
    if stash_count > 0:
        print(f"{ui.Colors.CYAN}Existing Stashes: {stash_count}{ui.Colors.RESET}")

    while True:
        print("Select action:")
        print("  1) Stash (tracked changes only) & continue")
        print("  2) Stash ALL (including untracked) & continue")
        if stash_count > 0:
            print("  3) Manage Stashes (List/Drop)")
            print("  4) Quit")
        else:
            print("  3) Quit")

        choice = ui.ask("Choice: ")

        if choice == '1':
            ui.info("Stashing tracked changes...")
            import time
            run(['stash', 'push', '-m', f"gitar-stash-{int(time.time())}"], capture_output=False)
            break
        elif choice == '2':
            ui.info("Stashing all changes (including untracked)...")
            import time
            run(['stash', 'push', '-u', '-m', f"gitar-stash-all-{int(time.time())}"], capture_output=False)
            break
        elif choice == '3':
            if stash_count > 0:
                _manage_stashes()
                # Re-evaluate stash count
                stash_list = run(['stash', 'list']).stdout.strip().splitlines()
                stash_count = len([x for x in stash_list if x])
                if stash_count == 0:
                    print(f"{ui.Colors.CYAN}No stashes left.{ui.Colors.RESET}")
                print()
            else:
                return False
        elif choice == '4':
            return False
        else:
            print("Invalid choice.")

    # Final check
    res = run(['status', '--porcelain'])
    if res.stdout.strip():
        ui.warn("Working tree still dirty (likely untracked files).")
        confirm = ui.ask("Proceed anyway? [y/N] ")
        if confirm.lower() != 'y':
            return False
    else:
        ui.info("Stashed. Remember to 'git stash pop' when done.")
    
    return True

def _manage_stashes():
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
