# A Chord-Based Peer-to-Peer System for Decentralized Academic File Sharing  
**Victoria Figueroa & Rafael Almeida**  
---

This project implements an experimental **peer-to-peer file sharing system** built on top of the **Chord Distributed Hash Table (DHT)**.

---

## Architectural Overview

The system is organized into four layers:

### 1. Client Layer
- Lightweight command-line clients written in Python.
- Issue upload, download, and lookup requests.
- Communicate only with a single peer via HTTP.

### 2. Application Layer (FastAPI)
- Implements all user-facing functionality.
- Manages ring creation, node joining, file uploads, metadata insertion, and file retrieval.
- Handles replication logic at the application layer.
- Exposes REST endpoints for peer-to-peer communication.

### 3. Adapter & Bridge Layer
- The adapter provides a Python interface to Chord operations such as hashing, joining, and successor lookup.
- The bridge is a Java component that interfaces directly with OpenChord.
- This layer abstracts away OpenChord’s implementation details and isolates Chord-specific logic from the rest of the system.

### 4. Chord Layer (OpenChord)
- Implements consistent hashing, routing, stabilization, and finger-table maintenance.
- Responsible for determining key ownership and routing lookup requests.
- Treated as a black-box overlay with minor interface modifications.

---

## Source Code Structure
src/
├── app.py                  # FastAPI server and application logic
├── adapter.py              # Python interface to Chord operations
├── Bridge.java              # Java bridge into OpenChord
├── data_store.py            # Local file storage abstraction
├── helpers.py               # Shared utility functions
│
├── demo/
│   └── client.py            # Interactive demo client
│
├── exp/                     # Experiment orchestration scripts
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
├── test.py                  # Local testing utilities
├── test_machines.json       # Test deployment configuration
├── tm1.json                 # Remote machine configs
├── tm2.json
├── tm3.json
└── tm4.json

















## Dev Setup

Python: 3.8

1. Create a Python virtual environment: `python3 -m venv .venv`
2. Activate the venv: `source .venv/bin/activate`
3. Install dependencies: `pip install -r requirements.txt`
4. Create `.env`: `cp .env.example .env`
4. Compile the Java bridge: `javac -d out -cp lib/openchord_1.0.5.jar src/Bridge.java`

## Executing the Project

1. Start the API app:

	```bash
	uvicorn src.app:app --host 0.0.0.0 --port 8123
	```

	(These values should match `UVICORN_HOST` / `APP_PORT` in `.env`.)

2. Start the interactive client:

	```bash
	python3 src/client.py
	```

3. Optionally run the automated client:

	```bash
	python3 src/auto_client.py
	```

## Configuration (.env)

This project is configured via environment variables loaded from a `.env` file.

1. Create your local `.env` from the template:

	```bash
	cp .env.example .env
	```

2. Edit `.env` to match your setup (ports, timeouts, storage dir, etc.).

Key variables:
- `APP_PORT`: FastAPI app port.
- `BOOTSTRAP_IP` / `BOOTSTRAP_PORT` (optional): if set, the client joins an existing ring; if unset, it creates a new ring.
- `CHORD_PORT_OFFSET` / `BRIDGE_PORT_OFFSET`: port offsets for OpenChord and the Java bridge.
- `STORAGE_DIR`: local storage directory.
- `APP_TIMEOUT_SECONDS`: app self-destruct timeout.


### Compiling OpenChord

Java: JDK 17, version 61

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
