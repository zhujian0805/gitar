from textual.app import App, ComposeResult
from textual.containers import Container, Vertical, Horizontal
from textual.widgets import Header, Footer, Static, Button, Label, Markdown
from textual.screen import Screen, ModalScreen
from textual import on, work
from textual.reactive import reactive
import time
from . import logic
from . import git

class DirtyScreen(ModalScreen):
    """Screen displayed when worktree is dirty."""
    
    CSS = """
    DirtyScreen {
        align: center middle;
        background: $background 80%;
    }
    #dirty-dialog {
        padding: 2;
        width: 60;
        height: auto;
        border: thick $error;
        background: $surface;
    }
    #dirty-title {
        text-style: bold;
        color: $error;
        text-align: center;
        margin-bottom: 1;
    }
    Button {
        width: 100%;
        margin-top: 1;
    }
    """

    def compose(self) -> ComposeResult:
        with Container(id="dirty-dialog"):
            yield Label("⚠️ Working Tree is Dirty", id="dirty-title")
            yield Label("You have uncommitted changes. You must clean your working tree before syncing.")
            yield Button("Stash (Tracked)", id="btn-stash", variant="warning")
            yield Button("Stash All (inc. Untracked)", id="btn-stash-all", variant="error")
            yield Button("Quit", id="btn-quit", variant="default")

    @on(Button.Pressed)
    def handle_dirty_actions(self, event: Button.Pressed):
        action = event.button.id
        if action == "btn-quit":
            self.app.exit(1)
        elif action == "btn-stash":
            logic.stash_changes(include_untracked=False, message=f"gitar-stash-{int(time.time())}")
            self.dismiss(True)
        elif action == "btn-stash-all":
            logic.stash_changes(include_untracked=True, message=f"gitar-stash-all-{int(time.time())}")
            self.dismiss(True)

class SyncRow(Static):
    """A row showing sync status between two refs."""
    
    DEFAULT_CSS = """
    SyncRow {
        layout: horizontal;
        height: auto;
        margin-bottom: 1;
        padding: 1;
        border: heavy $primary;
        background: $surface;
    }
    .status-label {
        width: 25%;
        content-align: left middle;
        text-style: bold;
    }
    .status-detail {
        width: 45%;
        content-align: center middle;
    }
    .actions {
        width: 30%;
        layout: horizontal;
        align: right middle;
    }
    Button {
        margin-left: 1;
        min-width: 10;
    }
    """

    def __init__(self, label: str, r1: str, r2: str, branch: str, allow_push: bool = False):
        super().__init__()
        self.label_text = label
        self.r1 = r1
        self.r2 = r2
        self.branch = branch
        self.allow_push = allow_push

    def compose(self) -> ComposeResult:
        yield Label(self.label_text, classes="status-label")
        yield Label("Checking...", classes="status-detail")
        with Container(classes="actions"):
            yield Button("Pull", id="btn-pull", variant="primary", disabled=True)
            yield Button("Push", id="btn-push", variant="warning", disabled=True)

    def update_status(self, ahead: str, behind: str):
        detail = self.query_one(".status-detail", Label)
        pull_btn = self.query_one("#btn-pull", Button)
        push_btn = self.query_one("#btn-push", Button)

        msg = []
        if ahead == "0" and behind == "0":
            msg.append("[green]✓ Synced[/green]")
            pull_btn.disabled = True
            push_btn.disabled = True
        else:
            if ahead != "0":
                msg.append(f"[yellow]↑ Ahead {ahead}[/yellow]")
                if self.allow_push:
                    push_btn.disabled = False
            else:
                push_btn.disabled = True
                
            if behind != "0":
                msg.append(f"[red]↓ Behind {behind}[/red]")
                pull_btn.disabled = False
            else:
                pull_btn.disabled = True
        
        detail.update("  ".join(msg))

class Dashboard(Container):
    def compose(self) -> ComposeResult:
        yield Label("Repository Sync Status", classes="section-title")
        yield Vertical(id="rows-container")
        yield Label("", id="status-msg")

    def on_mount(self):
        self.check_clean_state()

    def check_clean_state(self):
        if not logic.is_worktree_clean():
            def on_dismiss(result):
                if result:
                    self.load_status()
            self.app.push_screen(DirtyScreen(), on_dismiss)
        else:
            self.load_status()

    @work(exclusive=True)
    async def load_status(self):
        self.query_one("#status-msg", Label).update("Fetching updates...")
        logic.fetch_all()
        
        container = self.query_one("#rows-container", Vertical)
        container.remove_children()
        
        current_branch = logic.get_current_branch()
        
        # Origin vs Local
        if logic.remote_branch_exists("origin", current_branch):
            ahead, behind = logic.get_branch_sync_state(current_branch, "origin")
            row = SyncRow(f"Local vs Origin", current_branch, "origin", current_branch, allow_push=True)
            await container.mount(row)
            row.update_status(ahead, behind)
        else:
            await container.mount(Label(f"Branch '{current_branch}' not found on origin.", classes="warning"))
            
        # Upstream vs Local
        if logic.has_remote("upstream"):
            if logic.remote_branch_exists("upstream", current_branch):
                ahead, behind = logic.get_branch_sync_state(current_branch, "upstream")
                row = SyncRow(f"Local vs Upstream", current_branch, "upstream", current_branch, allow_push=False)
                await container.mount(row)
                row.update_status(ahead, behind)

        self.query_one("#status-msg", Label).update(f"Repo: {logic.get_repo_root()} | Branch: {current_branch}")

class GitarApp(App):
    CSS = """
    Screen {
        align: center middle;
    }
    Dashboard {
        width: 90%;
        max-width: 100;
        height: auto;
        padding: 1;
    }
    .section-title {
        text-align: center;
        text-style: bold;
        margin-bottom: 2;
    }
    .warning {
        color: yellow;
        margin: 1;
    }
    """
    
    BINDINGS = [("q", "quit", "Quit"), ("r", "refresh", "Refresh")]

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Dashboard()
        yield Footer()

    def action_quit(self):
        self.exit()

    def action_refresh(self):
        self.query_one(Dashboard).load_status()

    @on(Button.Pressed)
    def handle_buttons(self, event: Button.Pressed):
        if event.button.id in ("btn-pull", "btn-push"):
            row = event.button.parent.parent
            if isinstance(row, SyncRow):
                action = event.button.id
                if action == "btn-pull":
                    self.run_pull(row)
                elif action == "btn-push":
                    self.run_push(row)

    @work
    async def run_pull(self, row: SyncRow):
        remote_ref = f"{row.r2}/{row.branch}"
        res = logic.merge_ff_only(remote_ref)
        if res.returncode == 0:
            self.notify("Pull successful!")
            self.action_refresh()
        else:
            self.notify(f"Pull failed: {res.stderr}", severity="error")

    @work
    async def run_push(self, row: SyncRow):
        if row.r2 == "origin":
             res = logic.push_branch(row.r2, row.branch)
             if res.returncode == 0:
                 self.notify("Push successful!")
                 self.action_refresh()
             else:
                 self.notify(f"Push failed: {res.stderr}", severity="error")