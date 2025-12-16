- Determine if a custom protocol needs to be implemented or if an existing one suffices
- Audit current parameters to identify what is hard-coded vs. configurable
- Define custom Chord parameters best suited for the project
- **CRITICAL:** Implement file chunking for large files
- Finalize logic for the storage and retrieval of large files
- Implement "Wanted Files" lookup/retrieval
- Analyze behavior when a node fails (fault tolerance)
- Test system stability under high stress
- Measure and log total bandwidth used
- Document the reasoning behind the test setup
- Write a guide on how to set up the tests
- Thoroughly document the test files
- Create an installable version of the application
- Ensure there is an easy method to access/download the source code
- Record a full demo of the project
- Conduct a deep code review to fix "weird" logic and improve quality
- Finish writing the readme
- Implement a leave method that passes local files over the network
- Create a client that is automatic and randomly takes actions
- Create a way to retrieve logs and to interpret logs
- Implement way to upload files from anywhere in the computer, if that doesnt already work
- ALlow more choice on how to run the clients, localhost, localnetwork, public
- Check if the client is running, if not, shut yourself down for the app and the bridge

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