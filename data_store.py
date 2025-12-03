import os
from typing import Any


class DataStore:
    def __init__(self):
        self.store = {}
        self.initialize_storage()

    def initialize_storage(self):
        os.makedirs("storage", exist_ok=True)
        for filename in os.listdir("storage"):
            if filename.startswith("stored_file_"):
                key = int(filename.split("_")[-1])
                self.store[key] = filename

    def __setitem__(self, key: str, value: Any):
        self.store[key] = value

    def __getitem__(self, key: str) -> Any:
        return self.store.get(key, None)

    def __delitem__(self, key: str) -> None:
        if key in self.store:
            del self.store[key]


# upload requirements.txt c1 t1
