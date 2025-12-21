import subprocess
from gitar import commands as logic

def test_is_worktree_clean_dirty(temp_repo):
    # Make a change
    with open('file.txt', 'w') as f:
        f.write('changed')
    
    assert logic.is_worktree_clean() is False

def test_is_worktree_clean_clean(temp_repo):
    assert logic.is_worktree_clean() is True

def test_stash_changes(temp_repo):
    with open('file.txt', 'w') as f:
        f.write('changed')
    
    assert logic.is_worktree_clean() is False
    
    logic.stash_changes(message="test-stash")
    
    assert logic.is_worktree_clean() is True
    
    res = subprocess.run(['git', 'stash', 'list'], capture_output=True, text=True)
    assert "test-stash" in res.stdout
