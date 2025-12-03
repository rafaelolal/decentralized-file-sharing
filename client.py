import sys

import requests

SERVER_IP = "0.0.0.0"
SERVER_PORT_OFFSET = 1000

print("my client.py sys.argv:", sys.argv)
node_port = int(sys.argv[1])
server_port = int(node_port) + SERVER_PORT_OFFSET

print("Commands:")
# Don't need to take in server port here anymore since it's derived from client port
print("create <ip> <port>")
print("join <ip> <port> <contact_ip> <contact_port>")
print("upload <file_path> [<course_id> <tag>]")

while True:
    do = input(">>> ")

    parts = do.split(" ")

    if parts[0] == "create":
        ip = parts[1]
        url = f"http://{SERVER_IP}:{server_port}/create"
        resp = requests.get(
            url,
            params={"ip": ip, "port": node_port},
        )

        print("Got back: ", resp.text)

    if parts[0] == "join":
        ip = parts[1]
        contact_ip = parts[3]
        contact_port = int(parts[4])
        resp = requests.get(
            f"http://{SERVER_IP}:{server_port}/join",
            params={
                "ip": ip,
                "port": node_port,
                "contact_ip": contact_ip,
                "contact_port": contact_port,
            },
        )

        print("Got back: ", resp.text)

    if parts[0] == "upload":
        file_path = parts[1]
        course_id = None
        tag = None
        if len(parts) == 4:
            course_id = parts[2]
            tag = parts[3]

        params = {"file_path": file_path}
        if course_id is not None and tag is not None:
            params["course_id"] = course_id
            params["tag"] = tag

        resp = requests.get(
            f"http://{SERVER_IP}:{server_port}/upload",
            params=params,
        )

        print("Got back: ", resp.text)
