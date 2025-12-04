
Architecture

Client
* Is dumb
* Does all operations from the only node it knows about
->
Application layer (APIs)
* Is responsible for one node, the same as above
* Is only aware of the adapter and no longer directly interacts with the chord implementation
->
Chord adapter
* Wraps the relevant operations implemented below
->
Chord protocol implementation
* Do not have to use most of the stuff implemented here
* May have to do some minor editing/refactoring to decouple existing fucntionality

##### File Storage

Upload file with
    * a filename
    * a course id
    * and a tag
Have replicas
Have chunks (not implemented yet)

To search by course_id and tags
    * Need to hash course_id_tag

First
    * Find ID (node) for course_id_tag
    * Store in its memory
        * `{course_id_tag_key: [filename, ...]}`

Second
    * Generate replica file names
    * filename_1, filename_2, ....

Third
    * See which id is responsible for each replica
    * Store in its memory
        * `{filename_key: local_file_path}` 
    * Store locally
        * `stored_file_filename_key`

##### Chord Protocol Functions

The `chord_adapter` file only has to interact with the below low level implementations of the chord protocol provided by the code we found online.

###### `Node(ip, port)`
The class constructor. It initializes a new Chord node instance but does not connect it to a ring.

*   `ip` (`str`): The IP address the node will bind to.
*   `port` (`int`): The port number for Chord protocol communication.

###### `join(node_ip, node_port)`
Connects the node to an existing Chord ring. It contacts a known node (`node_ip:node_port`) to find its correct position and successor in the ring.

*   `node_ip` (`str`): The IP address of a known node already in the ring.
*   `node_port` (`int`): The port of the known node.

###### `find_successor(search_id)`
The core lookup function of the Chord protocol. Given a hash ID, it traverses the ring to find the node responsible for storing that ID.

*   `search_id` (`int`): The hash ID to look up.
*   Returns: A string in the format `"ip|port"` representing the contact information of the successor node.

###### `start()`
Starts the node's main operational loops in the background. This must be called after creating or joining a ring. It runs three essential processes in separate threads:
1.  A socket server to listen for incoming protocol messages.
2.  The `stabilize()` function to maintain the ring's integrity.
3.  The `fix_fingers()` function to update the finger table for efficient lookups.

###### `hash(message)`
A utility function to generate a hash ID for a given string. Your application layer should use this to ensure that keys (like filenames) are hashed using the exact same algorithm as the Chord nodes.

*   `message` (`str`): The string to be hashed.
*   Returns: An `int` representing the key's ID in the Chord ring's keyspace.

*Note: Other public methods like `stabilize()`, `notify()`, `fix_fingers()`, and `find_predecessor()` are considered internal to the protocol's operation. They are called automatically by the `start()` loop and should not be invoked directly by the application or adapter.*


## Dev Setup

1. Create a Python virtual environment: `python3 -m venv .venv`
2. Activate the venv: `source .venv/bin/activate`
3. Install dependencies: `pip install -r requirements.txt`
4. Run...




##### Execution Instructions

1.  **Compile Java:**
    Ensure `OpenChordBridge.java` is compiled and the `.class` file is available.
    ```bash
    javac -cp "dist/open-chord.jar:lib/log4j.jar:config" OpenChordBridge.java
    ```

2.  **Run Python Servers:**
    Open multiple terminals.
    
    *Terminal 1 (Node A):*
    ```bash
    uvicorn chord_protocol_interface:app --host 0.0.0.0 --port 51000
    ```
    
    *Terminal 2 (Node B):*
    ```bash
    uvicorn chord_protocol_interface:app --host 0.0.0.0 --port 51001
    ```

3.  **Run Client:**
    *Terminal 3:*
    ```bash
    # Create Node A (Port 50000)
    python client.py 50000
    >>> create 127.0.0.1 50000
    
    # In a new client session or different terminal for Node B (Port 50001)
    python client.py 50001
    >>> join 127.0.0.1 50001 127.0.0.1 50000
    
    # Upload file
    >>> upload my_document.pdf
    ```