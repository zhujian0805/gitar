import asyncio
from dataclasses import dataclass

from textual.app import App, ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import DataTable, Footer, Header, Input, Log, OptionList, Static

from . import git


@dataclass(frozen=True)
class Choice:
    label: str
    value: str


class ChoiceScreen(ModalScreen[str]):
    DEFAULT_CSS = """
    ChoiceScreen { align: center middle; }
    #dialog { padding: 1 2; border: round $accent; background: $panel; }
    #title { margin-bottom: 1; text-style: bold; }
    OptionList { height: auto; max-height: 20; }
    """

    def __init__(self, title: str, choices: list[Choice]) -> None:
        super().__init__()
        self._title = title
        self._choices = choices
        self._map = {c.label: c.value for c in choices}

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Static(self._title, id="title")
            yield OptionList(*[c.label for c in self._choices])

    def on_mount(self) -> None:
        # Size the frame to content (keep centered, avoid full-width dialogs).
        max_line = max([len(self._title), *[len(c.label) for c in self._choices]], default=len(self._title))
        width = max(24, min(max_line + 8, 90))
        self.query_one("#dialog").styles.width = width

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(self._map.get(event.option.prompt, ""))


class InputScreen(ModalScreen[str]):
    DEFAULT_CSS = """
    InputScreen { align: center middle; }
    #dialog { padding: 1 2; border: round $accent; background: $panel; }
    #title { margin-bottom: 1; text-style: bold; }
    Input { width: 100%; }
    """

    def __init__(self, title: str, placeholder: str = "") -> None:
        super().__init__()
        self._title = title
        self._placeholder = placeholder

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Static(self._title, id="title")
            yield Input(placeholder=self._placeholder)

    def on_mount(self) -> None:
        # Size the frame to content (keep centered, avoid full-width dialogs).
        max_line = max(len(self._title), len(self._placeholder))
        width = max(32, min(max_line + 10, 90))
        self.query_one("#dialog").styles.width = width

        self.query_one(Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.dismiss(event.value)


class GitarApp(App):
    """Textual UI for gitar."""

    CSS = """
    Screen { layout: vertical; }
    #body { height: 1fr; }
    DataTable { height: 12; }
    Log { height: 1fr; }
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
    ]

    def __init__(self, mode: str, args: list[str]) -> None:
        super().__init__()
        self._mode = mode
        self._args = args

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Vertical(id="body"):
            yield Static("", id="summary")
            yield DataTable(id="status")
            yield Log(id="log")
        yield Footer()

    def _log(self, message: str) -> None:
        self.query_one(Log).write_line(message)

    async def on_mount(self) -> None:
        table = self.query_one(DataTable)
        table.add_columns("Remote", "Branch", "Ahead", "Behind", "Status")
        self.query_one("#summary", Static).update("Loading…")

    async def on_ready(self) -> None:
        # Textual requires modal "wait for dismiss" interactions to run in a worker.
        self.run_worker(self._run_flow(), exclusive=True)

    async def _run_flow(self) -> None:
        if not await asyncio.to_thread(git.is_repo):
            self._log("Not inside a git repository.")
            await asyncio.sleep(0.2)
            self.exit(1)
            return

        branch = self._args[0] if self._args else await asyncio.to_thread(git.get_default_main_branch)

        # Commands with side effects should ensure clean worktree.
        if self._mode in {"fix", "origin", "upstream"}:
            ok = await self._ensure_clean_worktree()
            if not ok:
                self.exit(1)
                return

        if self._mode in {"all", "fix", "origin", "upstream"}:
            await self._fetch_all()

        if self._mode == "origin":
            await self._run_origin()
            self.exit(0)
            return

        if self._mode == "upstream":
            await self._run_upstream(branch)
            self.exit(0)
            return

        # check / all / fix
        await self._refresh_status(branch)

        if self._mode == "fix":
            await self._fix_branch(branch)
            await self._refresh_status(branch)
            self._log(f"Sync check for local/{branch} complete.")

        # Keep screen open until quit.

    async def _fetch_all(self) -> None:
        self._log("Fetching updates from all remotes…")
        await asyncio.to_thread(git.run, ["fetch", "--all", "--prune", "--tags"], True, False)

    async def _ensure_clean_worktree(self) -> bool:
        res = await asyncio.to_thread(git.run, ["status", "--porcelain"], True, False)
        if not res.stdout.strip():
            return True

        # Show status in a suspended terminal so user gets full git output.
        with self.suspend():
            git.run_interactive(["status", "--short"])

        choices = [
            Choice("Stash (tracked) & continue", "stash"),
            Choice("Stash ALL (incl. untracked) & continue", "stash_all"),
            Choice("Commit all & continue", "commit"),
            Choice("Discard ALL changes & continue", "discard"),
            Choice("Quit", "quit"),
        ]

        while True:
            action = await self.push_screen_wait(ChoiceScreen("Working tree not clean — select action", choices))

            if action == "stash":
                self._log("Stashing tracked changes…")
                import time

                await asyncio.to_thread(
                    git.run,
                    ["stash", "push", "-m", f"gitar-stash-{int(time.time())}"],
                    False,
                    False,
                )
                return True

            if action == "stash_all":
                self._log("Stashing all changes (including untracked)…")
                import time

                await asyncio.to_thread(
                    git.run,
                    ["stash", "push", "-u", "-m", f"gitar-stash-all-{int(time.time())}"],
                    False,
                    False,
                )
                return True

            if action == "commit":
                await asyncio.to_thread(git.run, ["add", "."], True, False)
                msg = (await self.push_screen_wait(InputScreen("Commit message"))).strip()
                if not msg:
                    self._log("Aborted commit (empty message).")
                    continue
                self._log("Committing…")
                with self.suspend():
                    rc = git.run_interactive(["commit", "-m", msg])
                if rc == 0:
                    return True

            if action == "discard":
                confirm = await self.push_screen_wait(
                    ChoiceScreen(
                        "This will PERMANENTLY ERASE all local changes. Continue?",
                        [Choice("No", "no"), Choice("Yes", "yes")],
                    )
                )
                if confirm == "yes":
                    await asyncio.to_thread(git.run, ["reset", "--hard", "HEAD"], True, False)
                    await asyncio.to_thread(git.run, ["clean", "-fd"], True, False)
                    return True

            if action == "quit":
                return False

    async def _branch_sync_state(self, branch: str, remote: str) -> tuple[str | None, str | None]:
        res = await asyncio.to_thread(
            git.run,
            [
                "rev-list",
                "--left-right",
                "--count",
                f"refs/heads/{branch}...refs/remotes/{remote}/{branch}",
            ],
            True,
            False,
        )
        if res.returncode != 0:
            return None, None
        ahead, behind = res.stdout.strip().split()
        return ahead, behind

    async def _has_remote(self, remote: str) -> bool:
        res = await asyncio.to_thread(git.run, ["remote", "get-url", remote], True, False)
        return res.returncode == 0

    async def _refresh_status(self, branch: str) -> None:
        repo_root = (await asyncio.to_thread(git.run, ["rev-parse", "--show-toplevel"], True, False)).stdout.strip()
        self.query_one("#summary", Static).update(f"Repo: {repo_root}    Branch: {branch}")

        table = self.query_one(DataTable)
        table.clear()

        for remote in ["upstream", "origin"]:
            if remote == "upstream" and not await self._has_remote("upstream"):
                continue

            # Verify remote branch exists
            exists = await asyncio.to_thread(
                git.run,
                ["show-ref", "--verify", "--quiet", f"refs/remotes/{remote}/{branch}"],
                True,
                False,
            )
            if exists.returncode != 0:
                table.add_row(remote, branch, "-", "-", "missing")
                continue

            ahead, behind = await self._branch_sync_state(branch, remote)
            status = "ok" if ahead == "0" and behind == "0" else "needs attention"
            table.add_row(remote, branch, ahead or "?", behind or "?", status)

    async def _fix_branch(self, branch: str) -> None:
        # Checkout branch silently
        await asyncio.to_thread(git.run, ["checkout", branch], True, False)

        remotes: list[str] = []
        if await self._has_remote("upstream"):
            remotes.append("upstream")
        remotes.append("origin")

        for remote in remotes:
            exists = await asyncio.to_thread(
                git.run,
                ["show-ref", "--verify", "--quiet", f"refs/remotes/{remote}/{branch}"],
                True,
                False,
            )
            if exists.returncode != 0:
                continue

            ahead, behind = await self._branch_sync_state(branch, remote)
            if ahead == "0" and behind == "0":
                continue

            await self._resolve_sync_issue(branch, remote, ahead or "0", behind or "0")

    async def _resolve_sync_issue(self, branch: str, remote: str, ahead: str, behind: str) -> None:
        title = f"Sync issue: local/{branch} vs {remote}/{branch} (ahead={ahead}, behind={behind})"

        choices = [
            Choice(f"Pull (ff-only) from {remote}/{branch}", "pull"),
            Choice(f"Rebase local/{branch} onto {remote}/{branch}", "rebase"),
        ]
        if remote == "origin":
            choices.append(Choice(f"Push local/{branch} -> {remote}/{branch}", "push"))
        choices.append(Choice("Skip", "skip"))

        action = await self.push_screen_wait(ChoiceScreen(title, choices))

        if action == "pull":
            if behind == "0":
                self._log("Nothing to pull (behind=0).")
                return
            self._log("Merging (ff-only)…")
            with self.suspend():
                git.run_interactive(["merge", "--ff-only", f"{remote}/{branch}"])

        elif action == "rebase":
            self._log("Rebasing…")
            with self.suspend():
                git.run_interactive(["rebase", f"{remote}/{branch}"])

        elif action == "push":
            if ahead == "0":
                self._log("Nothing to push (ahead=0).")
                return
            self._log("Pushing…")
            with self.suspend():
                git.run_interactive(["push", remote, f"{branch}:{branch}"])

        else:
            self._log("Skipped.")

    async def _run_origin(self) -> None:
        main = await asyncio.to_thread(git.get_default_main_branch)

        exists = await asyncio.to_thread(git.run, ["show-ref", "--verify", "--quiet", f"refs/heads/{main}"], True, False)
        if exists.returncode != 0:
            self._log(f"Creating local branch '{main}' to track origin/{main}…")
            with self.suspend():
                rc = git.run_interactive(["checkout", "-b", main, f"origin/{main}"])
            if rc != 0:
                return
        else:
            await asyncio.to_thread(git.run, ["checkout", main], True, False)

        self._log(f"Fast-forward merging origin/{main}…")
        with self.suspend():
            git.run_interactive(["merge", "--ff-only", f"origin/{main}"])

    async def _run_upstream(self, branch: str) -> None:
        if not await self._has_remote("upstream"):
            self._log("No 'upstream' remote configured.")
            return

        exists = await asyncio.to_thread(git.run, ["show-ref", "--verify", "--quiet", f"refs/heads/{branch}"], True, False)
        if exists.returncode != 0:
            self._log(f"Creating local branch '{branch}' to track upstream/{branch}…")
            with self.suspend():
                rc = git.run_interactive(["checkout", "-b", branch, f"upstream/{branch}"])
            if rc != 0:
                return
        else:
            await asyncio.to_thread(git.run, ["checkout", branch], True, False)

        self._log(f"Fast-forward merging upstream/{branch}…")
        with self.suspend():
            git.run_interactive(["merge", "--ff-only", f"upstream/{branch}"])


def run_tui(mode: str, args: list[str]) -> None:
    """CLI entrypoint for the Textual UI."""

    GitarApp(mode=mode, args=args).run()
