import json
import subprocess
import threading

machines_file = "test_machines.json"


def start_machine(machine, file_name, *args):
    ip = machine["ip"]
    cmd = (
        f"ssh -o StrictHostKeyChecking=no {ip} 'cd p4-final-victoria-rafael-project4 && .venv/bin/python -m src.exp.{file_name} {' '.join(map(str, args))}'",
    )

    result = subprocess.run(cmd, capture_output=True, text=True, shell=True)
    print(
        f"Command: {cmd}: ",
        "STDOUT:\n",
        result.stdout,
        "\nSTDERR:\n",
        result.stderr,
    )


with open(machines_file, "r") as f:
    machines = json.load(f)
    main_machine = machines[0]
    print("my main machine:", main_machine)

    other_machines = machines[1:]

    app_port = 8123
    wait_time = 15
    log_level = "warning"
    total_keys = 1000

    threads = []
    main_machine_thread = threading.Thread(
        target=start_machine,
        args=(
            main_machine,
            "latency_exp.py",
            app_port,
            wait_time,
            log_level,
            total_keys,
        ),
    )
    main_machine_thread.start()
    threads.append(main_machine_thread)

    wait_time = 60
    for idx, machine in enumerate(other_machines):
        machine_thread = threading.Thread(
            target=start_machine,
            args=(
                machine,
                "join_network.py",
                app_port,
                wait_time,
                log_level,
            ),
        )
        machine_thread.start()
        threads.append(machine_thread)

    for thread in threads:
        thread.join()

    print("Latency experiment completed.")
