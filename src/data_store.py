import os
from typing import Any


class DataStore:
    def __init__(self, storage_dir: str = "storage"):
        self.store = {}
        self.storage_dir = storage_dir
        self.initialize_storage()

    def initialize_storage(self):
        os.makedirs(self.storage_dir, exist_ok=True)
        for filename in os.listdir(self.storage_dir):
            if filename.startswith("stored_file_"):
                key = int(filename.split("_")[-1])
                self.store[key] = filename

    def __setitem__(self, key: Any, value: Any):
        self.store[key] = value

    def __getitem__(self, key: Any) -> Any:
        if key in self.store:
            return self.store[key]
        raise KeyError(key)

    def __contains__(self, key: Any) -> bool:
        return key in self.store

    def __delitem__(self, key: Any) -> None:
        if key in self.store:
            del self.store[key]
