import threading
from time import sleep

from src.exp.exp_helpers import get_machines_from_file, start_machine

machines = get_machines_from_file("test_machines.json")
main_machine = machines[0]
print("my main machine:", main_machine)

other_machines = machines[1:]

app_port = 8123
wait_time = 60
log_level = "warning"
total_keys = 3

threads = []
main_machine_thread = threading.Thread(
    target=start_machine,
    args=(
        wait_time,
        main_machine,
        "main_latency_exp",
        app_port,
        wait_time,
        log_level,
        total_keys,
    ),
)
main_machine_thread.start()

# Give the main machine some time to start up before other machines join
sleep(2)

threads.append(main_machine_thread)

wait_time = 60
main_machine_ip = main_machine["ip"]
main_machine_app_port = app_port
for idx, machine in enumerate(other_machines):
    machine_thread = threading.Thread(
        target=start_machine,
        args=(
            wait_time,
            machine,
            "join_network",
            app_port,
            main_machine_ip,
            main_machine_app_port,
            wait_time,
            log_level,
        ),
    )
    machine_thread.start()
    threads.append(machine_thread)

for thread in threads:
    thread.join()

print("Latency experiment completed.")
