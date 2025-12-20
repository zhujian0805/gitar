from . import commands


class GitarApp:
    """Legacy entrypoint kept for compatibility; text-only."""

    def run(self) -> None:
        commands.cmd_all([])
