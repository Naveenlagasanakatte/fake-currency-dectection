"""Application exceptions and HTTP error mapping."""


class AppError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class InvalidUploadError(AppError):
    pass


class ScanNotFoundError(AppError):
    def __init__(self, scan_id: str):
        super().__init__(f"Scan '{scan_id}' was not found.", 404)


class ScanConflictError(AppError):
    pass


class MissingStoredFileError(AppError):
    def __init__(self):
        super().__init__("The stored media file is missing.", 410)
