from unittest.mock import patch

from gitar import tui


def test_run_tui_calls_app_run():
    with patch.object(tui.GitarApp, "run", autospec=True) as mock_run:
        tui.run_tui("all", [])
        mock_run.assert_called_once()
