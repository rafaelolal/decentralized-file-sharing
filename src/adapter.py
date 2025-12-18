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
            self._started = True
            return self._bridge.join(local_url, bootstrap_url)

        url = f"ocsocket://{self.ip}:{self.chord_port}/"
        print(f"Creating Chord ring on {url}")
        self._started = True
        return str(self._bridge.create(url))

    def insert(self, key, value):
        self._bridge.insert(key, value)
        return ""

    def retrieve(self, key):
        # TODO: this method throws an error if there is only one node on the network or if the destination node does not have a predecessor yet. This can happen when the chord network is not yet stabilized correctly.
        try:
            return str(self._bridge.retrieve(key))
        except Exception as e:
            print("Error retrieving key from Chord network:", e)
            return None

    def remove(self, key, value):
        self._bridge.remove(key, value)
        return ""

    def leave(self):
        try:
            return str(self._bridge.leave())
        finally:
            self._started = False

    def find_successor(self, key):
        return str(self._bridge.findSuccessor(key))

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
        try:
            jpype.startJVM(jpype.getDefaultJVMPath(), classpath=classpath)
            return jpype.JClass("Bridge")()

        except Exception as e:
            print("Error starting JVM or creating Bridge:", e)
            # Using os._exit() because this code would be executed from within a FastAPI webserver which itself was executed within a thread
            # and because the code cannot continue if the Java bridge fails, it's best to just kill it
            # Raising the exception is not enough because the FastAPI webserver will gracefully ignore it.
            os._exit(1)
