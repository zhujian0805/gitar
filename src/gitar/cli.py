import sys
from typing import List

from . import commands
from . import git


SYNC_SUBCOMMANDS = {"fix", "check", "all", "origin", "upstream"}


def main() -> None:
    args = sys.argv[1:]

    if not args:
        default = git.get_config("gitar.default")
        if default:
            exit_code = git.run_interactive(default.split())
            sys.exit(exit_code)
        commands.cmd_fix([])
        return

    subcommand = args[0]
    subargs = args[1:]

    if subcommand == "sync":
        if not subargs:
            commands.cmd_fix([])
            return

        sync_cmd = subargs[0]
        sync_args = subargs[1:]

        if sync_cmd in SYNC_SUBCOMMANDS:
            getattr(commands, f"cmd_{sync_cmd}")(sync_args)
        else:
            # Allow: `gitar sync <branch>` as a shorthand for `gitar sync fix <branch>`
            commands.cmd_fix(subargs)
    elif subcommand in SYNC_SUBCOMMANDS:
        # Backwards-compatible aliases (undocumented): `gitar fix`, `gitar check`, ...
        getattr(commands, f"cmd_{subcommand}")(subargs)
    elif subcommand in ["-h", "--help", "help"]:
        print_help()
    else:
        # Pass through to git
        exit_code = git.run_interactive(args)
        sys.exit(exit_code)


def print_help() -> None:
    print(
        """Usage:
  gitar                       # Alias for: gitar sync fix (or run `gitar.default` config)
  gitar sync [branch]         # Shorthand for: gitar sync fix [branch]
  gitar sync fix [branch]     # Fetch + interactively fix vs origin/upstream
  gitar sync check [branch]   # Show ahead/behind status
  gitar sync all [branch]     # Fetch + check
  gitar sync origin           # Fast-forward mainline to origin
  gitar sync upstream [br]    # Fast-forward branch to upstream

  <git command>               # Any other command is passed to git
                              (e.g., gitar status, gitar commit -m \"...\")
"""
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted.")
        sys.exit(130)
