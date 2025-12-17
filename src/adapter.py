import os
from pathlib import Path

import jpype


class ChordAdapter:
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
        return str(self._bridge.retrieve(key))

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
        cwd = Path.cwd()

        classpath = [
            str(cwd / "out"),
            str(cwd / "config"),
            str(cwd / "lib" / "openchord_1.0.5.jar"),
        ]

        try:
            jpype.startJVM(jpype.getDefaultJVMPath(), classpath=classpath)
            return jpype.JClass("Bridge")()

        except Exception as e:
            print("Error starting JVM or creating Bridge:", e)
            os._exit(1)
