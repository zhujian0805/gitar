import sys
from typing import Optional

# ANSI Colors
class Colors:
    RESET = '\033[0m'
    BOLD = '\033[1m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    CYAN = '\033[36m'

def info(msg: str) -> None:
    print(f"{Colors.BLUE}::{Colors.RESET} {msg}")

def ok(msg: str) -> None:
    print(f"{Colors.GREEN}✓{Colors.RESET} {msg}")

def warn(msg: str) -> None:
    print(f"{Colors.YELLOW}! {msg}{Colors.RESET}", file=sys.stderr)

def err(msg: str) -> None:
    print(f"{Colors.RED}ERROR:{Colors.RESET} {msg}", file=sys.stderr)

def ask(prompt: str) -> str:
    try:
        return input(prompt)
    except EOFError:
        return ""
