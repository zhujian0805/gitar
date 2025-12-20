import os
from gitar import git

def test_is_repo(temp_repo):
    assert git.is_repo() is True
    
    # Go outside
    os.chdir('/')
    assert git.is_repo() is False

def test_get_default_main_branch(temp_repo):
    # We initialized with 'main' in conftest
    assert git.get_default_main_branch() == 'main'

def test_run_command(temp_repo):
    res = git.run(['rev-parse', '--is-inside-work-tree'])
    assert res.returncode == 0
    assert res.stdout.strip() == 'true'
