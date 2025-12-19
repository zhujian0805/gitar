import pytest
import subprocess
import os
import shutil
import tempfile

@pytest.fixture(autouse=True)
def disable_colors():
    os.environ['NO_COLOR'] = '1'
    yield
    del os.environ['NO_COLOR']

@pytest.fixture
def temp_repo():
    """Create a temporary git repository."""
    prev_dir = os.getcwd()
    tmp_dir = tempfile.mkdtemp()
    os.chdir(tmp_dir)
    
    # Initialize repo
    subprocess.run(['git', 'init', '-b', 'main'], check=True, capture_output=True)
    subprocess.run(['git', 'config', 'user.email', 'test@example.com'], check=True)
    subprocess.run(['git', 'config', 'user.name', 'Test User'], check=True)
    
    # Create an initial commit
    with open('file.txt', 'w') as f:
        f.write('hello')
    subprocess.run(['git', 'add', 'file.txt'], check=True)
    subprocess.run(['git', 'commit', '-m', 'initial'], check=True)
    
    yield tmp_dir
    
    os.chdir(prev_dir)
    shutil.rmtree(tmp_dir)
