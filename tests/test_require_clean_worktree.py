import os
from unittest.mock import patch
from gitar import git
import subprocess

def test_clean_worktree_commit_option(temp_repo):
    # Make a change
    with open('file.txt', 'w') as f:
        f.write('changed')
    
    # Verify it's dirty
    res = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True)
    assert 'file.txt' in res.stdout
    
    # Mock user input: '3' for Commit, then 'test commit message'
    with patch('gitar.git.ui.ask', side_effect=['3', 'test commit message']):
        with patch('gitar.git.ui.info') as mock_info:
            result = git.require_clean_worktree()
                
    assert result is True
    
    # Verify commit happened (status should be clean)
    # Note: Our code calls run_interactive(['commit', ...]), so we rely on the side effect if we don't mock run_interactive completely or if we let it run.
    # However, in the test above, I mocked run_interactive to return 0. This means the actual commit command WON'T run.
    # To test integration properly, I should NOT mock run_interactive for the commit command, but run_interactive interacts with stdio which might be annoying.
    # Actually, the code calls `run_interactive(['commit', '-m', msg])`. This is non-interactive commit because of -m.
    # But `run_interactive` implementation is `subprocess.run(['git'] + args).returncode`.
    # So it runs the real git command. That's fine! 
    
    # Let's re-do the mocking. We only need to mock ui.ask.
    # We DO NOT want to mock run_interactive because we want the real git commit to happen.
    
    with patch('gitar.git.ui.ask', side_effect=['3', 'test commit message']):
         result = git.require_clean_worktree()
         
    assert result is True
    
    # Verify status is clean
    res = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True)
    assert res.stdout.strip() == ''
    
    # Verify commit message
    res = subprocess.run(['git', 'log', '-1', '--pretty=%B'], capture_output=True, text=True)
    assert 'test commit message' in res.stdout


def test_clean_worktree_discard_option(temp_repo):
    # Make a change
    with open('file.txt', 'w') as f:
        f.write('changed')
    
    # Verify it's dirty
    res = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True)
    assert 'file.txt' in res.stdout
    
    # Mock user input: '4' for Discard, then 'y' for confirm
    with patch('gitar.git.ui.ask', side_effect=['4', 'y']):
         result = git.require_clean_worktree()
         
    assert result is True
    
    # Verify status is clean
    res = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True)
    assert res.stdout.strip() == ''
    
    # Verify file content is reverted
    with open('file.txt', 'r') as f:
        content = f.read()
    assert content == 'hello'
