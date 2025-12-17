import sys
import threading
from time import sleep

import uvicorn
from dotenv import load_dotenv

load_dotenv()

from src.app import app

app_port = int(sys.argv[1])
wait_time = int(sys.argv[2])
log_level = sys.argv[3]

config = uvicorn.run(app, host="0.0.0.0", port=app_port, log_level=log_level)
server = uvicorn.Server(config)

thread = threading.Thread(target=server.run, daemon=True)
thread.start()

sleep(wait_time)
