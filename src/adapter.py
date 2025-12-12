import atexit
import signal
import subprocess
import time
from pathlib import Path
from typing import Optional

import requests

CHORD_PORT_OFFSET = 1000
BRIDGE_PORT_OFFSET = 2000
# TODO: Let the user configure the Java binary path if needed or set it in env or set it automatically
JAVA_BIN = "java"
CWD = Path.cwd()
# TODO: Adjust the colon separator for Windows if needed
CLASSPATH = (
    f"{CWD / 'out'}:{CWD / 'config'}:{CWD / 'lib' / 'openchord_1.0.5.jar'}"
)


class ChordAdapter:
    def __init__(self, ip: str, server_port: int):
        self.ip = ip
        self.server_port = server_port
        self.chord_port = server_port + CHORD_PORT_OFFSET
        self.bridge_port = server_port + BRIDGE_PORT_OFFSET
        self.bridge_base_url = f"http://127.0.0.1:{self.bridge_port}"
        self.process: Optional[subprocess.Popen] = None

        atexit.register(self._cleanup)
        try:
            signal.signal(signal.SIGINT, self._signal_handler)
            signal.signal(signal.SIGTERM, self._signal_handler)
        except ValueError:
            # Installing signals only works in the main thread
            pass

    def start(
        self,
        contact_ip: Optional[str] = None,
        contact_server_port: Optional[int] = None,
    ) -> Optional[str]:
        self._start_java_bridge_process()
        if contact_ip and contact_server_port:
            contact_chord_port = contact_server_port + CHORD_PORT_OFFSET
            local_url = f"ocsocket://{self.ip}:{self.chord_port}/"
            bootstrap_url = f"ocsocket://{contact_ip}:{contact_chord_port}/"
            print(f"Joining Chord ring at {local_url} via {bootstrap_url}")
            return self._make_request(
                "/join", localUrl=local_url, bootstrapUrl=bootstrap_url
            )

        url = f"ocsocket://{self.ip}:{self.chord_port}/"
        print(f"Creating Chord ring on {url}")
        return self._make_request("/create", url=url)

    def insert_data(self, key: str, value: str) -> Optional[str]:
        return self._make_request("/insert", key=key, value=value)

    def retrieve_data(self, key: str) -> Optional[str]:
        return self._make_request("/retrieve", key=key)

    def remove_data(self, key: str, value: str) -> Optional[str]:
        return self._make_request("/remove", key=key, value=value)

    def leave_network(self) -> Optional[str]:
        return self._make_request("/leave")

    def find_successor(self, key: str) -> Optional[str]:
        return self._make_request("/find", key=key)

    def _make_request(self, endpoint: str, **kwargs) -> Optional[str]:
        response_body = None

        try:
            response = requests.get(
                f"{self.bridge_base_url}{endpoint}", params=kwargs, timeout=3
            )
            response_body = response.text
            response.raise_for_status()
            return response_body

        except requests.RequestException as exc:
            print(
                f"Adapter Error: {self.bridge_base_url} - {endpoint} - {kwargs} - {exc} - {response_body}"
            )
            return None

    def _start_java_bridge_process(self) -> None:
        cmd = [JAVA_BIN, "-cp", CLASSPATH, "Bridge", str(self.bridge_port)]
        self.process = subprocess.Popen(cmd)
        # Wait a bit for the bridge to start
        time.sleep(5)

    def _cleanup(self):
        if self.process and self.process.poll() is None:
            print("Stopping Java Bridge")
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                print("Java Bridge did not exit; killing")
                self.process.kill()
            finally:
                self.process = None

    def _signal_handler(self, signum, frame):
        self._cleanup()
        raise KeyboardInterrupt
