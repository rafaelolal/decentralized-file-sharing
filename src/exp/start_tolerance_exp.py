import sys
import threading
from time import sleep

from src.exp.exp_helpers import get_machines_from_file, start_machine

machines = get_machines_from_file(sys.argv[2])
main_machine = machines[0]
print("my main machine:", main_machine)

other_machines = machines[1:]

app_port = int(sys.argv[1])
wait_time = int(sys.argv[3])
log_level = "warning"
total_files = 10
leave_probability = float(sys.argv[4])

threads = []
main_machine_thread = threading.Thread(
    target=start_machine,
    args=(
        main_machine,
        "main_tolerance_exp",
        app_port,
        wait_time,
        log_level,
        total_files,
    ),
)
main_machine_thread.start()
threads.append(main_machine_thread)

# Give the main machine some time to start up before other machines join
sleep(10)

main_machine_ip = main_machine["ip"]
main_machine_app_port = app_port
for idx, machine in enumerate(other_machines):
    machine_thread = threading.Thread(
        target=start_machine,
        args=(
            machine,
            "join_network_then_leave",
            app_port,
            main_machine_ip,
            main_machine_app_port,
            wait_time,
            log_level,
            leave_probability,
        ),
    )
    machine_thread.start()
    threads.append(machine_thread)

    # Stagger
    sleep(0.25)

for thread in threads:
    thread.join()

print("Tolerance experiment completed.")
