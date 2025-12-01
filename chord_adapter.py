# This file will serve as an adapter to interface with the chord implementation we got from the internet
# It will create an Adapter class that wraps the relevant methods from the chord implementation
# Then we can use this Adapter class in our main application code
# The main application code will then have API endpoints that the client can call to interact with the chord DHT
# This way, if we decide to change the chord implementation in the future, we only need to change this adapter file