import sys
from unittest.mock import patch

from gitar import cli


def test_cli_help(capsys):
    with patch.object(sys, "argv", ["gitar", "--help"]):
        cli.main()
        captured = capsys.readouterr()
        assert "Usage:" in captured.out
        assert "gitar fix" in captured.out


def test_cli_pass_through():
    with patch("gitar.git.run_interactive") as mock_run:
        mock_run.return_value = 0
        with patch.object(sys, "argv", ["gitar", "status"]):
            try:
                cli.main()
            except SystemExit:
                pass
            mock_run.assert_called_once_with(["status"])


def test_cli_tui_routing():
    with patch("gitar.cli.tui.run_tui") as mock_run_tui:
        with patch.object(sys, "argv", ["gitar", "tui"]):
            cli.main()
            mock_run_tui.assert_called_once_with("all", [])


def test_cli_default_to_fix():
    with patch("gitar.git.get_config") as mock_conf:
        mock_conf.return_value = None
        with patch("gitar.cli.tui.run_tui") as mock_run_tui:
            with patch.object(sys, "argv", ["gitar"]):
                cli.main()
                mock_run_tui.assert_called_once_with("fix", [])


def test_cli_configured_default():
    with patch("gitar.git.get_config") as mock_conf:
        mock_conf.return_value = "status"
        with patch("gitar.git.run_interactive") as mock_run:
            mock_run.return_value = 0
            with patch.object(sys, "argv", ["gitar"]):
                try:
                    cli.main()
                except SystemExit:
                    pass
                mock_run.assert_called_once_with(["status"])
