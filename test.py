import io

import requests


def call_store_api(
    key: int,
    file_path: str,
    file_content: bytes,
    content_type: str = "application/octet-stream",
):
    """
    Makes a POST request to the /store endpoint to upload a file.

    Args:
        key (int): The key to associate with the file.
        file_path (str): The name to give the uploaded file.
        file_content (bytes): The content of the file to upload.
        content_type (str): The MIME type of the file.
    """
    # Assuming the FastAPI server is running on localhost:8000
    api_url = f"http://127.0.0.1:50000/store"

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


if __name__ == "__main__":
    # Example usage:
    test_key = 123
    test_file_name = "my_test_file.txt"
    test_file_content = b"This is a sample file content for testing the API."
    test_content_type = "text/plain"

    call_store_api(
        test_key, test_file_name, test_file_content, test_content_type
    )
