import os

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
            

    def put(self, key: str, data: bytes):
        self.store[key] = data

    def delete(self, key: str):
        if key in self.store:
            del self.store[key]

    def get(self, key: str) -> bytes:
        return self.store.get(key, None)