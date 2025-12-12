from time import sleep

from src.adapter import ChordAdapter

node = ChordAdapter("127.0.0.1", 50000)
node.start()

node2 = ChordAdapter("127.0.0.1", 50001)
node2.start("127.0.0.1", 50000)

print(node.insert_data("test_key", "test_value"))
print(node.insert_data("test_key", "test_value_2"))
print("test_key retrieve", node2.retrieve_data("test_key"))

print(node.find_successor("test_key"))
print(node2.find_successor("test_key"))

# print(node.remove_data("test_key", "test_value"))
# print(node2.retrieve_data("test_key"))

print("leaving node1")
print(node.leave_network())

node3 = ChordAdapter("127.0.0.1", 50002)
node3.start("127.0.0.1", 50001)

sleep(4)

print("leaving node2")
node2.leave_network()

sleep(4)

node2.leave_network()


print(node3.retrieve_data("test_key"))

print(node3.find_successor("test_key"))

node4 = ChordAdapter("127.0.0.1 ", 50003)
node4.start("127.0.0.1", 50002)

node4.leave_network()
print("leaving node3")
node3.leave_network()

sleep(5)
