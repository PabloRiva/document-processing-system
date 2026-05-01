"""
Domain exceptions

Using specific exception types instead of generic ValueError or Exception
allows each layer to catch exactly what it can handle and let the rest
propagate. Routes catch domain exceptions and map them to HTTP status codes.
"""


class ProcessNotFoundError(Exception):
    """Raised when a process_id does not exist in the repository."""
    def __init__(self, process_id: str) -> None:
        self.process_id = process_id
        super().__init__(f"Process '{process_id}' not found")


class ProcessAlreadyTerminalError(Exception):
    """Raised when an operation is requested on a finished process."""
    def __init__(self, process_id: str, status: str) -> None:
        self.process_id = process_id
        self.status = status
        super().__init__(f"Process '{process_id}' is already in terminal state: {status}")


class FolderNotFoundError(Exception):
    """Raised when the given folder path does not exist."""
    def __init__(self, folder_path: str) -> None:
        self.folder_path = folder_path
        super().__init__(f"Folder does not exist: '{folder_path}'")


class InvalidFolderError(Exception):
    """Raised when the given path exists but is not a directory."""
    def __init__(self, folder_path: str) -> None:
        self.folder_path = folder_path
        super().__init__(f"Path is not a directory: '{folder_path}'")


class NoFilesFoundError(Exception):
    """Raised when a folder contains no analyzable files."""
    def __init__(self, folder_path: str) -> None:
        self.folder_path = folder_path
        super().__init__(f"No .txt files found in folder: '{folder_path}'")


class StorageReadError(Exception):
    """Raised when a persisted process file cannot be read or parsed."""
    def __init__(self, process_id: str, reason: str) -> None:
        self.process_id = process_id
        super().__init__(f"Could not read process '{process_id}': {reason}")


class StorageWriteError(Exception):
    """Raised when a process cannot be persisted to disk."""
    def __init__(self, process_id: str, reason: str) -> None:
        self.process_id = process_id
        super().__init__(f"Could not save process '{process_id}': {reason}")