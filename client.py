import requests

chord_server_ip = "127.0.0.1"
chord_server_port = 8000

print("Commands:")
print("create <ip> <port>")
print("join <ip> <port> <contact_ip> <contact_port>")
while True:
    do = input(">>> ")

    parts = do.split(" ")
    if parts[0] == "create":
        ip = parts[1]
        port = int(parts[2])
        resp = requests.get(
            f"http://{chord_server_ip}:{chord_server_port}/create",
            params={"ip": ip, "port": port},
        )

        print("Got back: ", resp.text)

    if parts[0] == "join":
        ip = parts[1]
        port = int(parts[2])
        contact_ip = parts[3]
        contact_port = int(parts[4])
        resp = requests.get(
            f"http://{chord_server_ip}:{chord_server_port}/join",
            params={
                "ip": ip,
                "port": port,
                "contact_ip": contact_ip,
                "contact_port": contact_port,
            },
        )

        print("Got back: ", resp.text)
