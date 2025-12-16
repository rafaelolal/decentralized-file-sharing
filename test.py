from time import sleep

from src.adapter import ChordAdapter

node = ChordAdapter("127.0.0.1", 50000)
node.start()

node2 = ChordAdapter("127.0.0.1", 50001)
node2.start("127.0.0.1", 50000)

node3 = ChordAdapter("127.0.0.1", 50002)
node3.start("127.0.0.1", 50001)

node4 = ChordAdapter("127.0.0.1", 50003)
node4.start("127.0.0.1", 50002)

node5 = ChordAdapter("127.0.0.1", 50004)
node5.start("127.0.0.1", 50003)

print("my insert data", node.insert_data("test_key", "test_value"))
print("my insert data 2", node.insert_data("test_key", "test_value_2"))
print("my test_key retrieve", node2.retrieve_data("test_key"))

print("my print entries node1", node._print_entries())
print("my print entries node2", node2._print_entries())
print("my print entries node3", node3._print_entries())

print("my print finger table node1", node._print_finger_table())
print("my print finger table node2", node2._print_finger_table())
print("my print finger table node3", node3._print_finger_table())

print("my print successor list node1", node._print_successor_list())
print("my print successor list node2", node2._print_successor_list())
print("my print successor list node3", node3._print_successor_list())

print("my print references node1", node._print_references())
print("my print references node2", node2._print_references())
print("my print references node3", node3._print_references())

print("my print predecessor node1", node._print_predecessor())
print("my print predecessor node2", node2._print_predecessor())
print("my print predecessor node3", node3._print_predecessor())

print(node.find_successor("test_key"))
print(node2.find_successor("test_key"))

# print(node.remove_data("test_key", "test_value"))
# print(node2.retrieve_data("test_key"))

print("leaving node1")
print(node.leave_network())

print("leaving node2")
node2.leave_network()

sleep(4)

print("retrying leaveing node2")
node2.leave_network()


print(node3.retrieve_data("test_key"))

print(node3.find_successor("test_key"))

print("leaving node3")
# node3.leave_network()

sleep(5)
