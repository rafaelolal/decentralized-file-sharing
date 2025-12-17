import os

from src.helpers import _require_env


class DataStore:
    def __init__(self):
        self.store = {}
        # dotenv should already be loaded by the client
        self.storage_dir = _require_env("STORAGE_DIR")
        self.initialize_storage()

    def initialize_storage(self):
        # Create storage directory if it doesn't exist
        # and load existing files

        os.makedirs(self.storage_dir, exist_ok=True)
        for filename in os.listdir(self.storage_dir):
            if filename.startswith("stored_file_"):
                key = int(filename.split("_")[-1])
                self.store[key] = filename

    def __setitem__(self, key, value):
        self.store[key] = value

    def __getitem__(self, key):
        if key in self.store:
            return self.store[key]
        raise KeyError(key)

    def __contains__(self, key):
        return key in self.store

    def __delitem__(self, key):
        if key in self.store:
            del self.store[key]
