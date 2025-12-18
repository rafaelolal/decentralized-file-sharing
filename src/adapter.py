import os
from pathlib import Path

import jpype


class ChordAdapter:
    """
    Adapter class for interacting with a Chord distributed hash table using the OpenChord Java library via JPype.

    The importance of the adapter is that if the Chord implementation we use ever changes, we would only need
    to update this adapter rather than all the places in our codebase that interact with Chord.

    The core methods that an adapter needs to work with our application are: start, insert, retrieve, remove, leave, and find_successor
    """

    def __init__(self, ip, app_port, chord_port_offset):
        self.ip = ip
        self.app_port = app_port

        self._chord_port_offset = chord_port_offset
        self.chord_port = app_port + chord_port_offset

        self._bridge = self._start_bridge()

    def start(
        self,
        contact_ip=None,
        contact_app_port=None,
    ):
        if contact_ip and contact_app_port:
            contact_chord_port = contact_app_port + self._chord_port_offset
            local_url = f"ocsocket://{self.ip}:{self.chord_port}/"
            bootstrap_url = f"ocsocket://{contact_ip}:{contact_chord_port}/"
            print(f"Joining Chord ring at {local_url} via {bootstrap_url}")
            return self._bridge.join(local_url, bootstrap_url)

        url = f"ocsocket://{self.ip}:{self.chord_port}/"
        print(f"Creating Chord ring on {url}")
        return str(self._bridge.create(url))

    # All of the below basic chord operations can cause the following error when there is only one
    # node on the network and the network has not be stabilized yet
    # java.lang.NullPointerException: java.lang.NullPointerException: Cannot invoke "de.uniba.wiai.lspi.chord.service.impl.References.getSuccessor()" because "this.references" is null
    def insert(self, key, value):
        try:
            self._bridge.insert(key, value)
        except Exception as e:
            print("Error inserting key into Chord network:", e)
            return None

        return value

    def retrieve(self, key):
        try:
            return str(self._bridge.retrieve(key))
        except Exception as e:
            print("Error retrieving key from Chord network:", e)
            return None

    def remove(self, key, value):
        try:
            self._bridge.remove(key, value)
        except Exception as e:
            print("Error removing key from Chord network:", e)
            return None

        return value

    def leave(self):
        # Running this method always fails for some reason, the error is always a Java error from OpenChord
        # which we did not debug.
        # Also, although OpenChord has its robust leave and replication logic for managing network churn and what not,
        # a lot of leave logic is required from our application side too, but that was never implemented
        return str(self._bridge.leave())

    def find_successor(self, key):
        try:
            return str(self._bridge.findSuccessor(key))
        except Exception as e:
            print("Error finding successor in Chord network:", e)
            return None

    # Although the following methods are marked as private, they are in fact used externally for debugging and inspection purposes.
    # A production ready version of this prototype would likely not expose these methods at all despite them being made public by OpenChord
    def _print_entries(self):
        return str(self._bridge.printEntries())

    def _print_finger_table(self):
        return str(self._bridge.printFingerTable())

    def _print_successor_list(self):
        return str(self._bridge.printSuccessorList())

    def _print_references(self):
        return str(self._bridge.printReferences())

    def _print_predecessor(self):
        return str(self._bridge.printPredecessor())

    def _start_bridge(self):
        """
        Starts the JPype bridge to the Java OpenChord library.
        """

        cwd = Path.cwd()

        classpath = [
            str(cwd / "out"),
            str(cwd / "config"),
            str(cwd / "lib" / "openchord_1.0.5.jar"),
        ]

        # The below line of code throws a FileNotFound error for a file that likely verifiably exists in your machine
        # if your Python and Java JDK installations are in different architectures
        # This happened to me on a Mac where my Python installation was x86 while my JDK was ARM.
        # Also, you can only have one JVM per process, so you cannot create two ChordAdapter instances in one process
        # or you will get a "JVM is already started" error.
        try:
            jpype.startJVM(jpype.getDefaultJVMPath(), classpath=classpath)
            return jpype.JClass("Bridge")()

        except Exception as e:
            print("Error starting JVM or creating Bridge:", e)
            # Using os._exit() because this code would be executed from within a FastAPI webserver which itself was executed within a thread
            # and because the code cannot continue if the Java bridge fails, it's best to just kill it
            # Raising the exception is not enough because the FastAPI webserver will gracefully ignore it.
            os._exit(1)


# For debugging only
if __name__ == "__main__":
    import sys
    from time import sleep

    if sys.argv[1] == "one":
        node = ChordAdapter("127.0.0.1", 8123, 100)
        node.start()
        sleep(3)
        node.insert("hi", "hello1")
        print(node.retrieve("hi"))

    if sys.argv[1] == "two":
        node = ChordAdapter("127.0.0.1", 8124, 100)
        node.start("127.0.0.1", 8123)
        sleep(5)
        node.insert("hi", "hello3")
        print(node.retrieve("hi"))
