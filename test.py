import io

import requests


def call_store_api(
    key: int,
    file_path: str,
    file_content: bytes,
    content_type: str = "application/octet-stream",
):
    # Assuming the FastAPI server is running on localhost:8000
    api_url = f"http://127.0.0.1:51000/store"

    # The 'key' will be sent as a query parameter
    params = {"key": key}

    # The file will be sent as multipart/form-data
    # The dictionary key 'file' must match the FastAPI parameter name
    files = {"file": (file_path, io.BytesIO(file_content), content_type)}

    try:
        response = requests.post(api_url, params=params, files=files)

        # Raise an exception for bad status codes (4xx or 5xx)
        response.raise_for_status()

        print("API Call Successful!")
        print("Response JSON:", response.json())

    except requests.exceptions.RequestException as e:
        print(f"An error occurred: {e}")


def call_append_key(key: int, value: str):
    api_url = "http://127.0.0.1:51000/append_key"
    params = {"key": key, "value": value}

    try:
        response = requests.get(api_url, params=params)
        response.raise_for_status()
        print("Append API Call Successful!")
        print("Response JSON:", response.json())

    except requests.exceptions.RequestException as e:
        print(f"An error occurred: {e}")


def call_upload_api(file_path: str, course_id: str = None, tag: str = None):
    api_url = "http://127.0.0.1:51000/upload"
    params = {"file_path": file_path}
    if course_id is not None:
        params["course_id"] = course_id
    if tag is not None:
        params["tag"] = tag

    try:
        response = requests.get(api_url, params=params, timeout=10)
        response.raise_for_status()
        print("Upload API Call Successful!")
        print("Response JSON:", response.json())

    except requests.exceptions.RequestException as e:
        print(f"An error occurred: {e}")


# Example append_key call
call_append_key(1234, "additional_value")

call_upload_api("requirements.txt", course_id="CS101", tag="lecture_notes")

# if __name__ == "__main__":
#     # Example usage:
#     test_key = 123
#     test_file_name = "my_test_file.txt"
#     test_file_content = b"This is a sample file content for testing the API."
#     test_content_type = "text/plain"

#     call_store_api(
#         test_key, test_file_name, test_file_content, test_content_type
#     )
