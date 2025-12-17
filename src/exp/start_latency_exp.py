import threading
from time import sleep

from src.exp.exp_helpers import get_machines_from_file, start_machine

machines = get_machines_from_file("test_machines.json")
main_machine = machines[0]
print("my main machine:", main_machine)

other_machines = machines[1:]

app_port = 8123
wait_time = 180
log_level = "warning"
total_keys = 10

threads = []
main_machine_thread = threading.Thread(
    target=start_machine,
    args=(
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
sleep(10)

threads.append(main_machine_thread)

main_machine_ip = main_machine["ip"]
main_machine_app_port = app_port
for idx, machine in enumerate(other_machines):
    machine_thread = threading.Thread(
        target=start_machine,
        args=(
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

    # Stagger the starts a bit so the main node doesn't get blasted with joins
    sleep(0.25)

for thread in threads:
    thread.join()

print("Latency experiment completed.")
