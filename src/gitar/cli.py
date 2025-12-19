import sys
from . import git
from . import commands

def main():
    args = sys.argv[1:]
    
    if not args:
        commands.cmd_fix([])
        return

    subcommand = args[0]
    subargs = args[1:]

    # Custom commands
    if subcommand == 'fix':
        commands.cmd_fix(subargs)
    elif subcommand == 'check':
        commands.cmd_check(subargs)
    elif subcommand == 'all':
        commands.cmd_all(subargs)
    elif subcommand == 'origin':
        commands.cmd_origin(subargs)
    elif subcommand == 'upstream':
        commands.cmd_upstream(subargs)
    elif subcommand in ['-h', '--help', 'help']:
        print_help()
    else:
        # Pass through to git
        exit_code = git.run_interactive(args)
        sys.exit(exit_code)

def print_help():
    print("""Usage:
  gitar                 # Alias for: gitar fix
  gitar fix [branch]    # Fetch + interactively fix vs origin/upstream
  gitar check [branch]  # Show ahead/behind status
  gitar all [branch]    # Fetch + check
  gitar origin          # Fast-forward mainline to origin
  gitar upstream [br]   # Fast-forward branch to upstream
  
  <git command>         # Any other command is passed to git
                        (e.g., gitar status, gitar commit -m \"...\")
""")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted.")
        sys.exit(130)
