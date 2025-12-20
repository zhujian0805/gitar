from unittest.mock import MagicMock, patch, ANY
import pytest
from textual.widgets import Label, Button
from gitar.tui import GitarApp, Dashboard, SyncRow, DirtyScreen

@pytest.fixture
def mock_logic():
    with patch('gitar.tui.logic') as mock:
        # Default happy path configuration
        mock.is_worktree_clean.return_value = True
        mock.get_repo_root.return_value = "/mock/repo"
        mock.get_current_branch.return_value = "main"
        mock.remote_branch_exists.return_value = True
        mock.has_remote.return_value = True
        mock.get_branch_sync_state.return_value = ("0", "0")
        mock.stash_changes.return_value = MagicMock(returncode=0)
        yield mock

@pytest.mark.asyncio
async def test_dashboard_clean_state(mock_logic):
    app = GitarApp()
    async with app.run_test() as pilot:
        await pilot.pause()
        
        assert app.query_one(Dashboard) is not None
        
        status_msg = app.query_one("#status-msg", Label)
        # Check text content. 
        assert "Repo: /mock/repo" in str(status_msg.render())
        assert "Branch: main" in str(status_msg.render())
        
        rows = app.query(SyncRow)
        assert len(rows) == 2 
        
        row1 = rows[0]
        assert "Local vs Origin" in str(row1.query_one(".status-label", Label).render())
        assert "Synced" in str(row1.query_one(".status-detail", Label).render())
        
        mock_logic.fetch_all.assert_called()

@pytest.mark.asyncio
async def test_dashboard_dirty_state_quit(mock_logic):
    mock_logic.is_worktree_clean.return_value = False
    
    app = GitarApp()
    async with app.run_test() as pilot:
        await pilot.pause()
        assert isinstance(app.screen, DirtyScreen)
        await pilot.click("#btn-quit")
        assert not app.is_running

@pytest.mark.asyncio
async def test_dashboard_dirty_state_stash(mock_logic):
    mock_logic.is_worktree_clean.return_value = False
    
    app = GitarApp()
    async with app.run_test() as pilot:
        await pilot.pause()
        
        assert isinstance(app.screen, DirtyScreen)
        
        # Click Stash
        await pilot.click("#btn-stash")
        
        mock_logic.stash_changes.assert_called_with(include_untracked=False, message=ANY)
        
        # After stash, dashboard should load
        await pilot.pause()
        assert not isinstance(app.screen, DirtyScreen)
        assert isinstance(app.screen.query_one(Dashboard), Dashboard)

@pytest.mark.asyncio
async def test_sync_actions(mock_logic):
    # Setup: Local ahead of origin
    mock_logic.get_branch_sync_state.return_value = ("1", "0") 
    mock_logic.has_remote.return_value = False 
    mock_logic.push_branch.return_value = MagicMock(returncode=0)

    app = GitarApp()
    async with app.run_test() as pilot:
        await pilot.pause()
        
        row = app.query_one(SyncRow)
        push_btn = row.query_one("#btn-push", Button)
        
        assert not push_btn.disabled
        
        await pilot.click("#btn-push")
        await pilot.pause()
        
        mock_logic.push_branch.assert_called_with("origin", "main")
        assert mock_logic.fetch_all.call_count >= 2