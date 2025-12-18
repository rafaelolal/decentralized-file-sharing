## Experiments

These files are loosely documented because of their ad hoc and hacky nature, but I will try to give a brief summary of each file here.

* `exp_helpers.py`: are just helper functions like starting a remote machine, stopping a machine, starting the app, making an API call. Most of its functions are called by the remote machines, but the `start_machine` is the only one called by the computer that is orchestrating the experiemnt.
* `get_ips_in_order.py`: given the name of a location and an integer `N`, this will output a json string of `N` test machines starting at the given location and moving from west to east geographically.
* `join_network_then_leave.py`: given the necessary information to join a chord network, and some other parameters, this script will join an existing chord network, sit idle for a specified amount, and then randomly leave the network according to a probability variable.
* `join_network.py`: given the necessary information to join a chord network, this script will join the network and sit idle by the specified amount.
* `main_latency_exp.py`: this script describes the actions that the "main" node of a latency experiment should take (inserting keys and then retrieving those same keys and timing the latency). The secondary nodes in a latency experiment follow the instructions specified in `join_network.py` (in other words, the secondary nodes just sit there).
* `main_tolerance_exp.py`: this script describes the actions that the "main" node of a tolerance experiment should take (waiting for node to join the network, uploading files, waiting for nodes to leave the network, trying to download the same files).
* `start_latency_exp.py`: this is the orchestrating file for the latency experiment. More information about it is provided in the repo README.
* `start_tolerance_exp.py`: very similar to `start_latency_exp.py`