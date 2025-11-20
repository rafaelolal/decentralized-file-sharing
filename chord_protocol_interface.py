import threading

from fastapi import FastAPI

from chord_protocol import Node_DHT

app = FastAPI()


@app.get("/create")
def create_first_node(ip, port: int):
    node = Node_DHT.Node(ip, port)
    node.predecessor = Node_DHT.Node(ip, node.port)
    node.successor = Node_DHT.Node(ip, node.port)
    node.finger_table.table[0][1] = node
    print(
        "chord_server create_first_node starting node at {}:{}".format(
            ip, port
        )
    )

    thread = threading.Thread(target=node.start)
    thread.daemon = True
    thread.start()

    print("node started")

    return "Node created at {}:{}".format(ip, port)


@app.get("/join")
def create_new_node(ip: str, port: int, contact_ip: str, contact_port: int):
    node = Node_DHT.Node(ip, port)
    node.join(contact_ip, contact_port)

    thread = threading.Thread(target=node.start)
    thread.daemon = True
    thread.start()

    return "Node at {}:{} joined the ring via {}:{}".format(
        ip, port, contact_ip, contact_port
    )
