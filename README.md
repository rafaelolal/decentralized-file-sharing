On Ports

User inputs the first port: x
This port is used by the client to start the app server
Then the app sends x + 1000 to the Adapter to start the DHT
Then the adapter starts the bridge with x + 1000 + 1000


## Dev Setup

1. Create a Python virtual environment: `python3 -m venv .venv`
2. Activate the venv: `source .venv/bin/activate`
3. Install dependencies: `pip install -r requirements.txt`
4. Compile the Java bridge: `javac -d out -cp lib/openchord_1.0.5.jar src/Bridge.java`
5. Run...

### Compiling OpenChord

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