import json
import unittest
from unittest.mock import patch

from requests import Response

from TM1py.Exceptions import TM1pyRestException
from TM1py.Services.ProcessService import ProcessService
from TM1py.Services.RestService import RestService


def _async_response(content: bytes, status_code: int = 200, async_result: str = None) -> Response:
    response = Response()
    response.status_code = status_code
    response.reason = "OK"
    response.headers["Content-Type"] = "application/json; charset=utf-8"
    if async_result:
        response.headers["asyncresult"] = async_result
    response._content = content
    return response


class TestPollExecuteWithReturn(unittest.TestCase):

    def setUp(self):
        self.rest = RestService.__new__(RestService)
        self.rest._version = "12.6.4"
        self.processes = ProcessService(self.rest)

    def _poll(self, response: Response):
        with patch.object(self.rest, "retrieve_async_response", return_value=response):
            return self.processes.poll_execute_with_return("abc")

    def test_running_operation_returns_none(self):
        self.assertIsNone(self._poll(_async_response(b"", status_code=202)))

    def test_completed_process(self):
        body = json.dumps({"ProcessExecuteStatusCode": "CompletedSuccessfully", "ErrorLogFile": None}).encode()

        self.assertEqual(
            self._poll(_async_response(body, async_result="200 OK")), (True, "CompletedSuccessfully", None)
        )

    def test_failed_operation_raises_rest_exception(self):
        body = b'{"error":{"code":"174","message":"Operation has been canceled."}}'

        with self.assertRaises(TM1pyRestException) as context:
            self._poll(_async_response(body, async_result="500"))

        self.assertEqual(context.exception.status_code, 500)

    def test_failed_operation_in_binary_response_raises_rest_exception(self):
        body = b'{"error":{"code":"278","message":"not found"}}'
        content = (
            b"HTTP/1.1 404 Not Found\r\nContent-Type: application/json\r\nContent-Length: "
            + str(len(body)).encode()
            + b"\r\n\r\n"
            + body
        )

        with self.assertRaises(TM1pyRestException) as context:
            self._poll(_async_response(content))

        self.assertEqual(context.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
