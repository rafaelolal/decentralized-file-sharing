import json
import subprocess
import sys
import threading
from pathlib import Path
from time import sleep


def first_setup(server):
    ip = server["ip"]
    location = server["location"]

    setup_commands = [
        "chmod 600 ~/.ssh/id_rsa",
        "chmod 644 ~/.ssh/id_rsa.pub",
        "rm -rf p4-final-victoria-rafael-project4",
        'export GIT_SSH_COMMAND="ssh -o StrictHostKeyChecking=no"',
        "git clone git@github.com:bowdoin-dsys/p4-final-victoria-rafael-project4.git",
        "cd p4-final-victoria-rafael-project4",
        "python3 -m venv .venv",
        ".venv/bin/pip install -r requirements.txt",
    ]
    all_setup_commands = " && ".join(setup_commands)

    commands = [
        f"scp -o StrictHostKeyChecking=no ~/.ssh/id_rsa {ip}:~/.ssh/",
        f"scp -o StrictHostKeyChecking=no ~/.ssh/id_rsa.pub {ip}:~/.ssh/",
        f"ssh -o StrictHostKeyChecking=no {ip} '{all_setup_commands}'",
    ]

    log_folder = Path("remote_log")
    log_folder.mkdir(exist_ok=True)
    log_content = ""
    for cmd in commands:
        result = subprocess.run(
            cmd, capture_output=True, text=True, shell=True
        )
        # if result.returncode == 0:
        # continue

        log_content += f"Command: {cmd}\n"
        log_content += f"Return code: {result.returncode}\n"
        if result.stdout:
            log_content += f"Stdout:\n{result.stdout}\n"
        if result.stderr:
            log_content += f"Stderr:\n{result.stderr}\n"
        log_content += "-" * 50 + "\n"

    with open(f"remote_log/{location}_{ip}.log", "w") as log_file:
        log_file.write(log_content)


def update(server):
    ip = server["ip"]
    # location = server["location"]

    commands = [
        f"ssh -o StrictHostKeyChecking=no {ip} 'cd p4-final-victoria-rafael-project4 && git pull'",
    ]

    # log_folder = Path("remote_log")
    # log_folder.mkdir(exist_ok=True)
    # log_content = ""
    for cmd in commands:
        result = subprocess.run(
            cmd, capture_output=True, text=True, shell=True
        )
        print(
            f"Command: {cmd}: ",
            result.stdout,
            "\n\n",
            result.stderr,
        )

    #     # if result.returncode == 0:
    #     # continue
    #     log_content += f"Command: {' '.join(cmd)}\n"
    #     log_content += f"Return code: {result.returncode}\n"
    #     if result.stdout:
    #         log_content += f"Stdout:\n{result.stdout}\n"
    #     if result.stderr:
    #         log_content += f"Stderr:\n{result.stderr}\n"
    #     log_content += "-" * 50 + "\n"

    # with open(f"remote_log/{location}_{ip}.log", "w") as log_file:
    #     log_file.write(log_content)


def start_regular_client(server, port):
    ip = server["ip"]
    if ip == "54.205.35.150":
        commands = [
            f"ssh -o StrictHostKeyChecking=no {ip} 'cd p4-final-victoria-rafael-project4 && .venv/bin/python client.py 8123'",
        ]
        sleep(5)

    else:
        commands = [
            f"ssh -o StrictHostKeyChecking=no {ip} 'cd p4-final-victoria-rafael-project4 && .venv/bin/python client.py 54.205.35.150 8123 {port}'",
        ]

    for cmd in commands:
        result = subprocess.run(
            cmd, capture_output=True, text=True, shell=True
        )
        print(
            f"Command: {cmd}: ",
            result.stdout,
            "\n\n",
            result.stderr,
        )


def start_auto_client(server, create):
    ip = server["ip"]
    commands = [
        f"ssh -o StrictHostKeyChecking=no {ip} 'cd p4-final-victoria-rafael-project4 && .venv/bin/python -u src/auto_client.py {create}'",
    ]

    for cmd in commands:
        result = subprocess.run(
            cmd, capture_output=True, text=True, shell=True
        )
        print(
            f"Command: {cmd}: ", result.stdout, "\n\n", result.stderr, "\n\n"
        )


def collect_log_from_server(server):
    LOCAL_LOG_DESTINATION = Path("./remote_logs/")
    REMOTE_LOG_DIR = "~/p4-final-victoria-rafael-project4/logs/"

    ip = server["ip"]
    location = server["location"]

    print(f"Collecting logs from {location} ({ip})...")

    dest_path = LOCAL_LOG_DESTINATION
    dest_path.mkdir(parents=True, exist_ok=True)

    cmd = f"scp -r -o StrictHostKeyChecking=no {ip}:{REMOTE_LOG_DIR}* {dest_path}"

    result = subprocess.run(cmd, capture_output=True, text=True, shell=True)

    if result.returncode == 0:
        print(f"Successfully collected logs from {ip}")

    else:
        print(f"Failed to collect logs from {ip}.")
        print(f"Stderr: {result.stderr}")


def delete_repo_on_server(server):
    ip = server["ip"]
    commands = [
        f"ssh -o StrictHostKeyChecking=no {ip} 'rm -rf ~/p4-final-victoria-rafael-project4'",
    ]

    for cmd in commands:
        result = subprocess.run(
            cmd, capture_output=True, text=True, shell=True
        )
        print(
            f"Command: {cmd}: ",
            result.stdout,
            "\n\n",
            result.stderr,
        )


def send_env_file(server):
    ip = server["ip"]
    commands = [
        f"scp -o StrictHostKeyChecking=no .env_exp_example {ip}:~/p4-final-victoria-rafael-project4/src/exp/.env",
        f"scp -o StrictHostKeyChecking=no .env_demo_example {ip}:~/p4-final-victoria-rafael-project4/src/demo/.env",
    ]

    for cmd in commands:
        result = subprocess.run(
            cmd, capture_output=True, text=True, shell=True
        )
        print(
            f"Command: {cmd}: ",
            result.stdout,
            "\n\n",
            result.stderr,
        )


def delete_all_logs(server):
    ip = server["ip"]
    commands = [
        f"ssh -o StrictHostKeyChecking=no {ip} 'rm -rf ~/p4-final-victoria-rafael-project4/logs/*'",
    ]

    for cmd in commands:
        result = subprocess.run(
            cmd, capture_output=True, text=True, shell=True
        )
        print(
            f"Command: {cmd}: ",
            result.stdout,
            "\n\n",
            result.stderr,
        )


def delete_all_storage(server):
    ip = server["ip"]
    commands = [
        f"ssh -o StrictHostKeyChecking=no {ip} 'rm -rf ~/p4-final-victoria-rafael-project4/storage/*'",
    ]

    for cmd in commands:
        result = subprocess.run(
            cmd, capture_output=True, text=True, shell=True
        )
        print(
            f"Command: {cmd}: ",
            result.stdout,
            "\n\n",
            result.stderr,
        )


def kill_bridge_process(server):
    # pkill -9 -f 'Bridge'
    ip = server["ip"]
    commands = [
        f"ssh -o StrictHostKeyChecking=no {ip} 'pkill -9 -f Bridge'",
    ]
    for cmd in commands:
        result = subprocess.run(
            cmd, capture_output=True, text=True, shell=True
        )
        print(
            f"Command: {cmd}: ",
            result.stdout,
            "\n\n",
            result.stderr,
        )


def run_pip_install_requirements(server):
    ip = server["ip"]
    commands = [
        f"ssh -o StrictHostKeyChecking=no {ip} 'cd p4-final-victoria-rafael-project4 && .venv/bin/pip install -r requirements.txt'",
    ]

    for cmd in commands:
        result = subprocess.run(
            cmd, capture_output=True, text=True, shell=True
        )
        print(
            f"Command: {cmd}: ",
            result.stdout,
            "\n\n",
            result.stderr,
        )


def clear_ports(server):
    ip = server["ip"]
    commands = [
        f"ssh -o StrictHostKeyChecking=no {ip} '(/usr/sbin/fuser -k 8223/tcp || /sbin/fuser -k 8223/tcp) || true'",
        f"ssh -o StrictHostKeyChecking=no {ip} '(/usr/sbin/fuser -k 8123/tcp || /sbin/fuser -k 8123/tcp) || true'",
        f"ssh -o StrictHostKeyChecking=no {ip} '(/usr/sbin/fuser -k 8323/tcp || /sbin/fuser -k 8023/tcp) || true'",
    ]

    for cmd in commands:
        result = subprocess.run(
            cmd, capture_output=True, text=True, shell=True
        )
        print(
            f"Command: {cmd}: ",
            result.stdout,
            "\n\n",
            result.stderr,
        )


if len(sys.argv) != 3:
    print(
        "Usage: python deploy.py <setup|update|start_clients|start_auto_clients|collect_logs|delete_repo|send_env|delete_logs|kill_bridge|pip_install> <servers_file.json>"
    )
    sys.exit(1)

action = sys.argv[1]
servers_file = sys.argv[2]
print("my action is ", action)
print("my servers file is ", servers_file)
with open(servers_file, "r") as f:
    servers = json.load(f)
    threads = []
    for i, server in enumerate(servers):
        if action == "setup":
            t = threading.Thread(target=first_setup, args=(server,))
        elif action == "update":
            t = threading.Thread(target=update, args=(server,))
        elif action == "start_clients":
            t = threading.Thread(target=start_regular_client, args=(server,))
        elif action == "start_auto_clients":
            create = "create" if i == 0 else ""
            t = threading.Thread(
                target=start_auto_client, args=(server, create)
            )
        elif action == "collect_logs":
            t = threading.Thread(
                target=collect_log_from_server, args=(server,)
            )
        elif action == "delete_repo":
            t = threading.Thread(target=delete_repo_on_server, args=(server,))
        elif action == "send_env":
            t = threading.Thread(target=send_env_file, args=(server,))
        elif action == "delete_logs":
            t = threading.Thread(target=delete_all_logs, args=(server,))
        elif action == "kill_bridge":
            t = threading.Thread(target=kill_bridge_process, args=(server,))
        elif action == "pip_install":
            t = threading.Thread(
                target=run_pip_install_requirements, args=(server,)
            )
        elif action == "delete_storage":
            t = threading.Thread(target=delete_all_storage, args=(server,))
        elif action == "clear_ports":
            t = threading.Thread(target=clear_ports, args=(server,))
        else:
            print(
                "Unknown action. Use 'setup', 'update', 'start_clients', 'start_auto_clients', 'collect_logs', 'delete_repo', or 'send_env', 'delete_logs' or 'kill_bridge' or 'pip_install'."
            )
            sys.exit(1)

        # t will be defined in each branch above
        threads.append(t)
        t.start()

    for t in threads:
        t.join()
