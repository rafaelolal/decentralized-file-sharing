#!/usr/bin/env bash

client_port=$1
server_port=$((client_port + 1000))

# Function to clean up background processes on exit
cleanup() {
    echo "Shutting down server..."
    kill "$server_pid"
    wait "$server_pid" 2>/dev/null
}

# Trap script exit, SIGINT, and SIGTERM signals to run the cleanup function
trap cleanup EXIT SIGINT SIGTERM

# Start the FastAPI server in the background
echo "Starting server..."
fastapi dev chord_protocol_interface.py --port $server_port &
server_pid=$!

# Give the server a moment to start or fail
sleep 2

# Check if the server process is still running. If not, it likely failed to start.
if ! kill -0 "$server_pid" 2>/dev/null; then
    echo "Server failed to start." >&2
    exit 1
fi

# Wait a moment for the server to initialize
sleep 2

# Start the client in the foreground
echo "Starting client on port $client_port..."
python3 client.py $client_port