## A Chord-Based Peer-to-Peer System for Decentralized Academic File Sharing  

This project implements an experimental peer-to-peer file sharing system built on top of the Chord Distributed Hash Table (DHT).

### Architectural Overview

The system is organized into four layers:

#### 1. Client Layer
- Lightweight command-line clients written in Python.
- Issue upload, download, and lookup requests.
- Communicate only with a single peer via HTTP.

#### 2. Application Layer (FastAPI)
- Implements all user-facing functionality.
- Manages ring creation, node joining, file uploads, metadata insertion, and file retrieval.
- Handles replication logic at the application layer.
- Exposes REST endpoints for peer-to-peer communication.

#### 3. Adapter & Bridge Layer
- The adapter provides a Python interface to Chord operations such as hashing, joining, and successor lookup.
- The bridge is a Java component that interfaces directly with OpenChord.
- This layer abstracts away OpenChord’s implementation details and isolates Chord-specific logic from the rest of the system.

#### 4. Chord Layer (OpenChord)
- Implements consistent hashing, routing, stabilization, and finger-table maintenance.
- Responsible for determining key ownership and routing lookup requests.
- Treated as a black-box overlay with minor interface modifications.

### Source Code Structure

```
src/
├── adapter.py              # Python interface to Chord operations
├── app.py                  # FastAPI server and application logic
├── Bridge.java             # Java bridge into OpenChord
├── data_store.py           # Local file storage abstraction
├── helpers.py              # Shared utility functions
│
├── demo/
│   └── client.py           # Interactive demo client
│
├── exp/                    # Experiment orchestration scripts
│   ├── exp_helpers.py
│   ├── get_ips_in_order.py
│   ├── join_network.py
│   ├── join_network_then_leave.py
│   ├── main_latency_exp.py
│   ├── main_tolerance_exp.py
│   ├── remote_scripts.py
│   ├── start_latency_exp.py
│   └── start_tolerance_exp.py
│
machines/                   # JSON files storing the IPs of remote machines
│   ...
│
config/                      # OpenChord configurations 
│   ...
│
lib/                        # Compiled OpenChord .jar
│   ...
│
out/                        # Compiled Java bridge classes
│   ...
│
results/                    # Project presentation, final paper, video demo, experiment results, etc.
│   ...
├── test.py                 # Local testing utilities
├── .env_demo_example       # .env required for demos
├── .env_exp_example        # .env required for experiments
```

### Dev Setup

Python: 3.8
Java: 17, 61

1. Create a Python virtual environment: `python3 -m venv .venv`
2. Activate the venv: `source .venv/bin/activate`
3. Install dependencies: `pip install -r requirements.txt`
4. Create `.env`:
	* `cp .env_demo_example src/demo/.env`
	* `cp .env_exp_example src/exp/.env` (although not usually running experiments locally, rather on remote machines)
4. Compile the Java bridge: `javac -d out -cp lib/openchord_1.0.5.jar src/Bridge.java` (not required as the `.class` files are already in `out`)

### Executing the Project

In this project, the Fast API app is not initialized as usual via the `uvicorn` command. Instead it is run in a daemon thread by the client that will interact with it. Additionally, the way that the Python code interacts with the Java OpenChord implementation is not over the network. Instead, we make use of `jpype1` which allows Python to directly interact with a JVM. These two choices greatly simplify our architecture from three processes (the client, the app, and the bridge) into one process (the client) which starts a thread (the app), which then initializes the JVM.

Very important note if using a Mac: if your Python installation architecture is different than your Java JDK (for example, the Python executable is x86 while the JDK is ARM), then `jpype1` cannot start the JVM. To verify the architecture of your installations use the below commands.

* `python -c "import platform; print(platform.machine())"`
* `/usr/libexec/java_home -V`

Look for `arm64` or `x86_64`. If you see a mismatch, you must reinstall so that they do match. This project is using both as `x86_64`.

#### Demos

1. Copy over the `.env_demo_example`, and make any necessary changes.
2. Review the command line arguments for `src/demo/client`: `python -m src.demo.client -h`
3. Create the Chord network `python -m src.demo.client`

If demoing on localhost, use a different port for joining nodes. If you are demoing on the local network, configure that on the `.env`.

#### Experiments

This project has two main experiments, a latency test and a network tolerance test. The way that experiments are executed is as follows:

1. Each experiment has an orchestrator (`start_latency_exp.py`).
2. Each experiment has a main Chord node that takes all the actions, and has secondary nodes that simply participate in the network.
	* Actions are described by a script (`main_latency_exp.py` and `join_network.py` for example).
3. Beyond the necessary configuration in the `.env_exp_example`, each experiment run can be configured by command line arguments.
4. Because of the concurrent nature of the experiments, they make use of `time.sleep()` to ensure that actions are taken in certain orders.
	* For example, the idea for the tolerance experiment is that the main node creates the network, it waits for all other nodes to join the network, then the main node uploads files to the network, then secondary nodes probabilistically leave the network, then the main node tries to retrieve the files.
	* Because of how sensitive and unpredictable this system can be, the `sleep()` values were tuned by hand experimentally and are mostly hardcoded into the experiment scripts.

To support the experiments, there is a very disorganized file, `remote_scripts.py`, that executes commands on remote machines.

An example run of an experiment can look something like this:
1. Update the machines by pulling from the remote repo: `python ./src/exp/remote_scripts.py update ./remote_machines.json`
2. Kill all programs in the desired ports to avoid binding errors: `python ./src/exp/remote_scripts.py clear_ports ./remote_machines.json`
3. Start the latency experiment on the machines specified in `tm3.json`: `python -m src.exp.start_latency_exp 8125 tm3.json 270`

### Configuration (.env)

This project uses a combination of environment files and command line arguments. The demo and experimentation environments require different `.env` configurations, and use various command line arguments. The demo client provided has a `-h` flag, but documentation for the experimentation scripts is more limited.

### Compiling OpenChord

Java: JDK 17, version 61

The `.jar` file is already provided in the `lib` folder, but this is what we originally did to get it.

1. Visit https://sourceforge.net/projects/open-chord/
2. Download the source code
3. Install the Apache Ant build tool
4. Navigate to the source code directory\*\*
5. Execute: `ant clean`
6. Execute: `ant compile`\*\*\*
7. Execute: `ant dist`

\*\*: There are some required changes to OpenChord if recompiling.
\*\*\*: This step may not be required and it causes 4 errors regarding text encoding which requires the deletion of invalid characters.


#### Changes Made to OpenChord Source Code

These changes involve making an otherwise protected element public. This was the easiest fix to make OpenChord work nicely with the existing architecture of the project. OpenChord is very strict in terms of the interface it exposes. It literally only exposes proper dictionary methods (`get`, `del`, `add`, etc). And, without a `findSuccessor(key) -> Node` method, this application would be incapable of using the peers' local storage (an important requirement). 

The elements made public were:
1. `src > de > uniba > wiai > lspi > chord > service > impl > ChordImpl.java > ChordImpl > findSuccessor(ID)`
2. `src > de > uniba > wiai > lspi > chord > service > impl > HashFunction.java > HashFunction`
3. `src > de > uniba > wiai > lspi > chord > service > impl > HashFunction.java > HashFunction > getHashKey(Key)`
