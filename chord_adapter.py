# This file will serve as an adapter to interface with the chord implementation we got from the internet
# It will create an Adapter class that wraps the relevant methods from the chord implementation
# Then we can use this Adapter class in our main application code
# The main application code will then have API endpoints that the client can call to interact with the chord DHT
# This way, if we decide to change the chord implementation in the future, we only need to change this adapter file

import threading
from typing import Optional

from chord_protocol.Node_DHT import Node as NodeImplementation


class NodeAdapter:
    def __init__(self, ip, port, node_cls=NodeImplementation):
        self.node = node_cls(ip, port)

    def start(self, contact_ip=None, contact_port=None):
        if bool(contact_ip) != bool(contact_port):
            raise ValueError(
                "Both contact_ip and contact_port must be provided together"
            )

        # First node, create new ring
        if not contact_ip and not contact_port:
            self.node.predecessor = self.node
            self.node.successor = self.node
            self.node.finger_table.table[0][1] = self.node

        # Join existing ring
        else:
            self.node.join(contact_ip, contact_port)

        thread = threading.Thread(target=self.node.start)
        thread.daemon = True
        thread.start()

    def search(self, key) -> Optional[tuple[str, int]]:
        ip_port = self.node.find_successor(key)
        if ip_port == "None":
            return None

        ip, port = ip_port.split("|")
        return ip, int(port)

    def hash(self, key: str) -> int:
        return self.node.hash(key)
