import unittest
from unittest.mock import MagicMock

from TM1py.Services.SessionService import SessionService


def _mock_session_service(active_session: dict):
    """A SessionService wired to a MagicMock REST layer (no live server).

    GET /ActiveSession answers with a single session entity, as the server does.
    """
    rest = MagicMock()
    rest.version = "11.8.02200.2"

    def fake_get(url, **kwargs):
        response = MagicMock()
        if url == "/ActiveSession":
            response.json.return_value = dict(active_session)
        else:
            raise AssertionError(f"unexpected GET {url}")
        return response

    rest.GET.side_effect = fake_get
    return rest, SessionService(rest)


class TestGetCurrent(unittest.TestCase):

    def test_returns_the_active_session(self):
        rest, sessions = _mock_session_service(
            {"@odata.context": "$metadata#Sessions/$entity", "ID": 4106, "Context": "TM1py", "Active": True}
        )

        session = sessions.get_current()

        rest.GET.assert_called_once_with("/ActiveSession")
        self.assertEqual(session, {"ID": 4106, "Context": "TM1py", "Active": True})

    def test_returns_the_active_session_without_odata_context(self):
        _, sessions = _mock_session_service({"ID": 4106, "Context": "TM1py", "Active": True})

        self.assertEqual(sessions.get_current(), {"ID": 4106, "Context": "TM1py", "Active": True})


if __name__ == "__main__":
    unittest.main()
