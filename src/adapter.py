import atexit
import os
import signal
import subprocess
import time
from pathlib import Path
from typing import Optional

import requests
from dotenv import load_dotenv

from .helpers import _require_env

load_dotenv()


def _get_classpath() -> str:
    configured = os.getenv("JAVA_CLASSPATH")
    if configured:
        return configured

    cwd = Path.cwd()
    return (
        f"{cwd / 'out'}:{cwd / 'config'}:{cwd / 'lib' / 'openchord_1.0.5.jar'}"
    )


JAVA_BIN = _require_env("JAVA_BIN")


class ChordAdapter:
    def __init__(self, ip: str, app_port: int):
        self.ip = ip
        self.app_port = app_port

        self.chord_port_offset = int(_require_env("CHORD_PORT_OFFSET"))
        self.bridge_port_offset = int(_require_env("BRIDGE_PORT_OFFSET"))
        self.bridge_timeout_seconds = os.getenv("BRIDGE_TIMEOUT_SECONDS")
        self.bridge_startup_sleep_seconds = float(
            _require_env("BRIDGE_STARTUP_SLEEP_SECONDS")
        )

        self.chord_port = app_port + self.chord_port_offset
        self.bridge_port = app_port + self.bridge_port_offset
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
        contact_app_port: Optional[int] = None,
    ) -> Optional[str]:
        self._start_java_bridge_process()
        if contact_ip and contact_app_port:
            contact_chord_port = contact_app_port + self.chord_port_offset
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

    def _print_entries(self) -> Optional[str]:
        return self._make_request("/print/entries")

    def _print_finger_table(self) -> Optional[str]:
        return self._make_request("/print/fingertable")

    def _print_successor_list(self) -> Optional[str]:
        return self._make_request("/print/successorlist")

    def _print_references(self) -> Optional[str]:
        return self._make_request("/print/references")

    def _print_predecessor(self) -> Optional[str]:
        return self._make_request("/print/predecessor")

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
        env = os.environ.copy()
        env["BRIDGE_PORT"] = str(self.bridge_port)
        if self.bridge_timeout_seconds:
            env["BRIDGE_TIMEOUT_SECONDS"] = self.bridge_timeout_seconds

        cmd = [JAVA_BIN, "-cp", _get_classpath(), "Bridge"]
        self.process = subprocess.Popen(cmd, env=env)
        # Wait a bit for the bridge to start
        time.sleep(self.bridge_startup_sleep_seconds)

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
