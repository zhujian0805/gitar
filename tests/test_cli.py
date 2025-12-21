import sys
from unittest.mock import patch

from gitar import cli


def test_cli_help(capsys):
    with patch.object(sys, "argv", ["gitar", "--help"]):
        cli.main()
        captured = capsys.readouterr()
        assert "Usage:" in captured.out
        assert "gitar sync" in captured.out


def test_cli_pass_through():
    with patch("gitar.git.run_interactive") as mock_run:
        mock_run.return_value = 0
        with patch.object(sys, "argv", ["gitar", "status"]):
            try:
                cli.main()
            except SystemExit:
                pass
            mock_run.assert_called_once_with(["status"])


def test_cli_subcommand_routing():
    with patch("gitar.cli.commands.cmd_all") as mock_cmd_all:
        with patch.object(sys, "argv", ["gitar", "sync", "all"]):
            cli.main()
            mock_cmd_all.assert_called_once_with([])


def test_cli_default_to_fix():
    with patch("gitar.git.get_config") as mock_conf:
        mock_conf.return_value = None
        with patch("gitar.cli.commands.cmd_fix") as mock_cmd_fix:
            with patch.object(sys, "argv", ["gitar"]):
                cli.main()
                mock_cmd_fix.assert_called_once_with([])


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
