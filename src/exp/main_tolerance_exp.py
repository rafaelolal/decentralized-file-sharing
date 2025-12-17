import os
import random
import sys
from time import sleep, time

from dotenv import load_dotenv

from src.exp.exp_helpers import (
    get_public_ip,
    make_request,
    start_app_in_thread,
    stop_app_in_thread,
)

load_dotenv()
print("CURRENT_ENV:", os.getenv("CURRENT_ENV"))

from src.app import app

public_ip = get_public_ip()

app_port = int(sys.argv[1])
wait_time = int(sys.argv[2])
log_level = sys.argv[3]
total_files = int(sys.argv[4])

_server, _thread = start_app_in_thread(app, app_port, log_level)

try:
    status, body = make_request(app_port, "/create", port=app_port)
    if status != 200:
        os._exit(1)

    # IMPORTANT! MUST WAIT FOR ALL OTHER NODES TO JOIN!!! BEFORE UPLOADING FILES
    sleep(wait_time // 3)

    valid_course_ids = [
        "c1",
        "c2",
        "c3",
        "c4",
        "c5",
        "c6",
        "c7",
        "c8",
        "c9",
        "c10",
    ]
    valid_course_tags = ["t1", "t2", "t3", "t4", "t5"]
    for i in range(total_files):
        # create dummy files
        file_path = f"temp_file_{i}.txt"
        file_content = f"This is the content of file {i}."
        course_id = valid_course_ids[i % len(valid_course_ids)]
        course_tag = valid_course_tags[i % len(valid_course_tags)]

        with open(file_path, "w") as f:
            f.write(file_content)

        status_code, body = make_request(
            app_port,
            "/upload",
            file_path=file_path,
            course_id=course_id,
            tag=course_tag,
        )

        if status_code != 200:
            print(f"{time()}: Failed to upload file '{file_path}': {body}\n")

    # IMPORTANT!!!! MUST WAIT FOR SOME NODES TO LEAVE!!! BEFORE RETRIEVING FILES
    sleep(wait_time // 3)

    for course_id in valid_course_ids:
        for course_tag in valid_course_tags:
            status, body = make_request(
                app_port,
                "/search",
                course_id=course_id,
                tag=course_tag,
            )
            if status != 200:
                print(
                    f"{time()}: Failed to search for files with course_id={course_id} and tag={course_tag}: {body}\n"
                )
                continue

            available_files = body
            print("my available files:", available_files)
            if len(available_files) == 0 or available_files == [""]:
                print(
                    f"{time()}: No files found for course_id={course_id} and tag={course_tag}\n"
                )
                continue

            chosen_file = random.choice(available_files)
            print("my chosen file:", chosen_file)
            print(
                f"{time()}: Downloading file '{chosen_file}' with course_id={course_id} and tag={course_tag}\n"
            )
            status, body = make_request(
                app_port,
                "/download",
                filename=chosen_file,
            )
            if status != 200:
                print(
                    f"{time()}: Failed to download file '{chosen_file}': {body}\n"
                )

            else:
                print(
                    f"{time()}: Successfully downloaded file '{chosen_file}'\n"
                )

finally:
    stop_app_in_thread(_server, _thread, 5)
    os._exit(0)
