"""
TxtFileDiscovery

"""

import os

from config.settings import SUPPORTED_EXTENSIONS
from core.exceptions import FolderNotFoundError, InvalidFolderError
from core.interfaces import FileDiscovery


class TxtFileDiscovery(FileDiscovery):

    def find_files(self, folder_path: str) -> list[str]:
        self._validate_folder(folder_path)
        return self._collect_supported_files(folder_path)

    def _validate_folder(self, folder_path: str) -> None:
        if not os.path.exists(folder_path):
            raise FolderNotFoundError(folder_path)
        if not os.path.isdir(folder_path):
            raise InvalidFolderError(folder_path)

    def _collect_supported_files(self, folder_path: str) -> list[str]:
        return sorted(
            os.path.join(folder_path, filename)
            for filename in os.listdir(folder_path)
            if self._is_supported(filename)
            and os.path.isfile(os.path.join(folder_path, filename))
        )

    def _is_supported(self, filename: str) -> bool:
        return any(filename.endswith(ext) for ext in SUPPORTED_EXTENSIONS)