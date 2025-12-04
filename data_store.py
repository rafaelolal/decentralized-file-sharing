import os
import sys
from typing import Any


class DataStore:
    def __init__(self):
        self.store = {}
        self.initialize_storage()

    def initialize_storage(self):
        print("my initializing storage directory")
        os.makedirs("storage", exist_ok=True)
        for filename in os.listdir("storage"):
            print("my found file in storage:", filename)
            if filename.startswith("stored_file_"):
                key = int(filename.split("_")[-1])
                self.store[key] = filename

        print("my initialized storage with files:", self.store)

    def __setitem__(self, key: Any, value: Any):
        print("my setting item in DataStore:", key, value)
        self.store[key] = value

    def __getitem__(self, key: Any) -> Any:
        print("my getting item from DataStore:", key)
        if key in self.store:
            return self.store[key]
        raise KeyError(key)

    def __contains__(self, key: Any) -> bool:
        print("my checking if key in DataStore:", key)
        return key in self.store

    def __delitem__(self, key: Any) -> None:
        if key in self.store:
            del self.store[key]


# upload requirements.txt c1 t1
