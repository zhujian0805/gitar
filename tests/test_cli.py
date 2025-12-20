import sys
from unittest.mock import patch, MagicMock
from gitar import cli

def test_cli_help(capsys):
    with patch.object(sys, 'argv', ['gitar', '--help']):
        try:
            cli.main()
        except SystemExit:
            pass
        captured = capsys.readouterr()
        assert "Usage:" in captured.out
        assert "sync" in captured.out

def test_cli_pass_through():
    # Mock git.run_interactive to see if it's called
    with patch('gitar.git.run_interactive') as mock_run:
        mock_run.return_value = 0
        with patch.object(sys, 'argv', ['gitar', 'status']):
            try:
                cli.main()
            except SystemExit:
                pass
            mock_run.assert_called_once_with(['status'])

def test_cli_sync_routing():
    # Test that 'gitar sync check' calls tui.GitarApp.run
    with patch('gitar.tui.GitarApp') as mock_app_cls:
        mock_app = mock_app_cls.return_value
        with patch.object(sys, 'argv', ['gitar', 'sync', 'check']):
            cli.main()
            mock_app.run.assert_called_once()

def test_cli_default_to_sync():
    # Test that 'gitar' with no args calls tui.GitarApp.run
    with patch('gitar.git.get_config') as mock_conf:
        mock_conf.return_value = None
        with patch('gitar.tui.GitarApp') as mock_app_cls:
            mock_app = mock_app_cls.return_value
            with patch.object(sys, 'argv', ['gitar']):
                cli.main()
                mock_app.run.assert_called_once()

def test_cli_configured_default():
    # Test that 'gitar' uses configured default if present
    with patch('gitar.git.get_config') as mock_conf:
        mock_conf.return_value = "status"
        with patch('gitar.git.run_interactive') as mock_run:
            mock_run.return_value = 0
            with patch.object(sys, 'argv', ['gitar']):
                try:
                    cli.main()
                except SystemExit:
                    pass
                # Should eventually call git.run_interactive(['status'])
                mock_run.assert_called_once_with(['status'])