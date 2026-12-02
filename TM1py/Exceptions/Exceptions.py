# -*- coding: utf-8 -*-

# TM1py Exceptions are defined here
import re
from typing import List, Mapping, Optional


class TM1pyTimeout(Exception):
    """Exception for timeout during a REST request."""

    def __init__(self, method: str, url: str, timeout: float):
        """
        :param method: HTTP method used
        :param url: URL of the request
        :param timeout: Timeout in seconds
        """
        self.method = method
        self.url = url
        self.timeout = timeout

    def __str__(self):
        return f"Timeout after {self.timeout} seconds for '{self.method}' request with url :'{self.url}'"


class TM1pyVersionException(Exception):
    """Exception for usage of a feature requiring a higher TM1 server version."""

    def __init__(self, function: str, required_version, feature: str = None, max_version=None):
        """
        :param function: Name of the function
        :param required_version: Required (minimum) TM1 server version
        :param feature: Optional feature name
        :param max_version: Optional exclusive upper bound; when set, the feature
            requires a server version *below* this (e.g. a v11-only feature with
            ``max_version='12.0.0'``).
        """
        self.function = function
        self.required_version = required_version
        self.feature = feature
        self.max_version = max_version

    def __str__(self):
        if self.max_version:
            require_string = f"requires TM1 server version < '{self.max_version}'"
        else:
            require_string = f"requires TM1 server version >= '{self.required_version}'"
        if self.feature:
            return f"'{self.feature}' feature of function '{self.function}' {require_string}"
        else:
            return f"Function '{self.function}' {require_string}"


class TM1pyVersionDeprecationException(Exception):
    """Exception for usage of a deprecated feature."""

    def __init__(self, function: str, deprecated_in_version):
        """
        :param function: Name of the function
        :param deprecated_in_version: Version in which the function was deprecated
        """
        self.function = function
        self.deprecated_in_version = deprecated_in_version

    def __str__(self):
        return f"Function '{self.function}' has been deprecated in TM1 server version >= '{self.deprecated_in_version}'"


class TM1pyPermissionException(Exception):
    """Exception for missing permissions."""

    def __init__(self, function: str, required_permission: str):
        """
        :param function: Name of the function
        :param required_permission: Name of the required permission (e.g., 'admin', 'DataAdmin', 'SecurityAdmin', 'OperationsAdmin')
        """
        self.function = function
        self.required_permission = required_permission

    def __str__(self):
        return f"Function '{self.function}' requires {self.required_permission} permissions"


class TM1pyNotAdminException(TM1pyPermissionException):
    """Exception for missing admin permissions."""

    def __init__(self, function: str):
        """
        :param function: Name of the function
        """
        super().__init__(function, "admin")


class TM1pyNotDataAdminException(TM1pyPermissionException):
    """Exception for missing DataAdmin permissions."""

    def __init__(self, function: str):
        """
        :param function: Name of the function
        """
        super().__init__(function, "DataAdmin")


class TM1pyNotSecurityAdminException(TM1pyPermissionException):
    """Exception for missing SecurityAdmin permissions."""

    def __init__(self, function: str):
        """
        :param function: Name of the function
        """
        super().__init__(function, "SecurityAdmin")


class TM1pyNotOpsAdminException(TM1pyPermissionException):
    """Exception for missing OperationsAdmin permissions."""

    def __init__(self, function: str):
        """
        :param function: Name of the function
        """
        super().__init__(function, "OperationsAdmin")


class TM1pyException(Exception):
    """The default exception for TM1py."""

    def __init__(self, message):
        """
        :param message: Exception message
        """
        self.message = message

    def __str__(self):
        return self.message


class TM1pyRestException(TM1pyException):
    """Exception for failing REST operations."""

    def __init__(self, response: str, status_code: int, reason: str, headers: Mapping):
        """
        :param response: Response text
        :param status_code: HTTP status code
        :param reason: Reason phrase
        :param headers: HTTP headers
        """
        super(TM1pyRestException, self).__init__(response)
        self._status_code = status_code
        self._reason = reason
        self._headers = headers

    @property
    def status_code(self):
        """HTTP status code."""
        return self._status_code

    @property
    def reason(self):
        """Reason phrase."""
        return self._reason

    @property
    def response(self):
        """Response text."""
        return self.message

    @property
    def headers(self):
        """HTTP headers."""
        return self._headers

    def __str__(self):
        return "Text: '{}' - Status Code: {} - Reason: '{}' - Headers: {}".format(
            self.message, self._status_code, self._reason, self._headers
        )


class TM1pyNetworkException(TM1pyException):
    """Exception for network/upstream errors where the request never reached TM1.

    Raised when a non-JSON response is received (e.g. an HTML block page from
    Cloudflare or another WAF/proxy), indicating the issue is infrastructure-level
    rather than a TM1 REST API error.

    Intentionally does NOT subclass TM1pyRestException so that existing
    `except TM1pyRestException` handlers do not swallow infrastructure-level
    failures. Both remain siblings under TM1pyException.
    """

    def __init__(self, response: str, status_code: int, reason: str, headers: Mapping):
        """
        :param response: Response text (e.g. raw HTML from a block page)
        :param status_code: HTTP status code
        :param reason: Reason phrase
        :param headers: HTTP headers
        """
        super().__init__(response)
        self._status_code = status_code
        self._reason = reason
        self._headers = headers
        self._ray_id = self._extract_cloudflare_ray_id(response, headers)

    @staticmethod
    def _extract_cloudflare_ray_id(text: str, headers: Mapping) -> Optional[str]:
        """Extract Cloudflare Ray ID from an HTML block page, if present."""
        ray_id = headers.get("CF-RAY", "")
        if ray_id:
            return ray_id
        match = re.search(r"Ray ID[:\s]+([a-f0-9]+)", text, re.IGNORECASE)
        return match.group(1) if match else None

    @property
    def status_code(self) -> int:
        """HTTP status code."""
        return self._status_code

    @property
    def reason(self) -> str:
        """Reason phrase."""
        return self._reason

    @property
    def response(self) -> str:
        """Response text."""
        return self.message

    @property
    def headers(self) -> Mapping:
        """HTTP headers."""
        return self._headers

    @property
    def ray_id(self) -> Optional[str]:
        """Cloudflare Ray ID if the block page contained one, else None."""
        return self._ray_id

    def __str__(self) -> str:
        msg = (
            f"Network/upstream error — request was likely blocked before reaching TM1. "
            f"Status Code: {self._status_code} - Reason: '{self._reason}'"
        )
        if self._ray_id:
            msg += f" - Cloudflare Ray ID: {self._ray_id}"
        return msg


class TM1pyWriteFailureException(TM1pyException):
    """Exception for complete failure of write operations."""

    def __init__(self, statuses: List[str], error_log_files: List[str]):
        """
        :param statuses: List of failed statuses
        :param error_log_files: List of error log file paths
        """
        self.statuses = statuses
        self.error_log_files = error_log_files

        message = f"All {len(self.statuses)} write operations failed. Details: {self.error_log_files}"
        super(TM1pyWriteFailureException, self).__init__(message)


class TM1pyWritePartialFailureException(TM1pyException):
    """Exception for partial failure of write operations."""

    def __init__(self, statuses: List[str], error_log_files: List[str], attempts: int):
        """
        :param statuses: List of failed statuses
        :param error_log_files: List of error log file paths
        :param attempts: Total number of attempts
        """
        self.statuses = statuses
        self.error_log_files = error_log_files
        self.attempts = attempts

        message = (
            f"{len(self.statuses)} out of {self.attempts} write operations failed partially. "
            f"Details: {self.error_log_files}"
        )
        super(TM1pyWritePartialFailureException, self).__init__(message)


class TM1pyExportFailureException(TM1pyException, RuntimeError):
    """Exception for a failed export of cube data to a file in the file store (blob).

    Subclasses RuntimeError, which the blob read paths raised before, so existing handlers keep catching it.
    """

    def __init__(self, status: str, error_log_file: str):
        """
        :param status: status of the export process
        :param error_log_file: name of the TI error log file
        """
        self.status = status
        self.error_log_file = error_log_file

        message = f"Failed writing to blob with TI. Status: '{status}' log: '{error_log_file}'"
        super(TM1pyExportFailureException, self).__init__(message)


class TM1pyFileTransferException(TM1pyException):
    """Exception for a copy between file stores that sent a different number of bytes than the source holds."""

    def __init__(self, file_name: str, sent: int, expected: int):
        """
        :param file_name: name of the source file
        :param sent: bytes sent to the target
        :param expected: bytes the source file holds (without a UTF-8 BOM)
        """
        self.file_name = file_name
        self.sent = sent
        self.expected = expected

        message = (
            f"Transfer of '{file_name}' sent {sent} bytes, expected {expected}. "
            f"The source connection may have dropped or the source file changed during the transfer"
        )
        super(TM1pyFileTransferException, self).__init__(message)
