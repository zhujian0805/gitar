from unittest.mock import patch

from gitar.tui import GitarApp


def test_tui_runs_text_status():
    with patch("gitar.tui.commands.cmd_all") as mock_all:
        GitarApp().run()
        mock_all.assert_called_once_with([])
