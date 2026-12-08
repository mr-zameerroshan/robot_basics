#!/usr/bin/env python3
"""Log-based integration checks for robot_basics (ROS 2 Jazzy, Linux/WSL).

Run after building and sourcing the workspace. All logs are actual ROS output.
The test uses an isolated ROS domain; choose an unused ID with --domain-id.
"""
import argparse
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time


class Verification:
    def __init__(self, output, domain_id):
        self.output = output
        self.env = os.environ.copy()
        self.env.update(ROS_DOMAIN_ID=str(domain_id),
                        ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST",
                        RCUTILS_COLORIZED_OUTPUT="0",
                        RCUTILS_LOGGING_BUFFERED_STREAM="0")
        # Avoid the deprecated discovery variable overriding the chosen range.
        self.env.pop("ROS_LOCALHOST_ONLY", None)
        self.processes = {}
        self.results = []

    def start(self, name):
        path = self.output / f"{name}.log"
        with path.open("w", encoding="utf-8") as log:
            process = subprocess.Popen(
                ["ros2", "run", "robot_basics", name], env=self.env,
                stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        self.processes[name] = process

    def logs(self, name):
        return (self.output / f"{name}.log").read_text(
            encoding="utf-8", errors="replace")

    def check_running(self):
        for name, process in self.processes.items():
            if process.poll() is not None:
                raise RuntimeError(f"{name} exited early (code {process.returncode})")

    def wait_for(self, label, condition, timeout=20):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.check_running()
            if condition():
                self.passed(label)
                return
            time.sleep(0.1)
        raise RuntimeError(f"Timed out: {label}")

    def passed(self, label):
        message = f"PASS: {label}"
        self.results.append(message)
        print(message, flush=True)

    def parameter(self, node, name, value):
        command = ["ros2", "param", "set", f"/{node}", name, value]
        result = subprocess.run(command, env=self.env, capture_output=True,
                                text=True, timeout=20)
        with (self.output / "parameter_commands.log").open("a", encoding="utf-8") as log:
            log.write(f"$ {' '.join(command)}\n{result.stdout}{result.stderr}\n")
        if result.returncode != 0 or "Set parameter successful" not in result.stdout:
            raise RuntimeError(f"Parameter update failed: {node}/{name}: "
                               f"{result.stdout}{result.stderr}")

    def battery_readings(self):
        return [float(x) for x in re.findall(r"Battery: ([0-9.]+)%",
                                             self.logs("health_publisher"))]

    def run(self):
        self.start("robot_subscriber")
        self.start("robot_publisher")
        self.wait_for("Repeated default status messages received",
                      lambda: self.logs("robot_subscriber").count(
                          "Received: 'Robot is operational'") >= 3)
        self.parameter("robot_publisher", "status_message", "Robot is navigating")
        self.wait_for("Runtime status parameter propagated to subscriber",
                      lambda: self.logs("robot_subscriber").count(
                          "Received: 'Robot is navigating'") >= 2)

        self.start("health_monitor")
        self.start("health_publisher")
        self.wait_for("Battery monitor receives normal readings",
                      lambda: "Battery level normal:" in self.logs("health_monitor"))
        self.wait_for("Simulated battery publishes at least three readings",
                      lambda: len(self.battery_readings()) >= 3)
        readings = self.battery_readings()
        if readings[:3] != [100.0, 99.0, 98.0]:
            raise RuntimeError(f"Unexpected initial battery readings: {readings[:3]}")
        self.passed("Battery starts at 100% and decreases by one percentage point")
        self.parameter("health_monitor", "low_battery_threshold", "100.0")
        self.wait_for("Low-battery warning triggered",
                      lambda: "LOW BATTERY:" in self.logs("health_monitor"))
        baseline = len(self.battery_readings())
        self.wait_for("Three further low-battery publications",
                      lambda: len(self.battery_readings()) >= baseline + 3)
        if self.logs("health_monitor").count("LOW BATTERY:") != 1:
            raise RuntimeError("Expected exactly one warning while battery remains low")
        self.passed("Duplicate low-battery warnings suppressed during observation")
        self.parameter("health_monitor", "low_battery_threshold", "10.0")
        self.wait_for("Recovery detected after lowering threshold",
                      lambda: "Battery returned to normal:" in self.logs("health_monitor"))
        self.parameter("health_monitor", "low_battery_threshold", "100.0")
        self.wait_for("A new low-battery transition warns again",
                      lambda: self.logs("health_monitor").count("LOW BATTERY:") >= 2)
        self.check_running()

    def cleanup(self):
        for process in self.processes.values():
            try:
                os.killpg(process.pid, signal.SIGINT)
            except ProcessLookupError:
                pass
        for process in self.processes.values():
            try:
                process.wait(timeout=4)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--domain-id", type=int, default=73,
                        help="unused ROS domain ID (default: 73)")
    parser.add_argument("--output", type=Path,
                        help="new or empty output directory; defaults to a temporary directory")
    args = parser.parse_args()
    if not 0 <= args.domain_id <= 101:
        parser.error("choose a domain ID from 0 to 101")
    if not shutil.which("ros2"):
        parser.error("ros2 not found; source ROS 2 Jazzy and the built workspace")
    output = args.output or Path(tempfile.mkdtemp(prefix="robot_basics_"))
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        parser.error(f"output directory is not empty: {output}")
    test = Verification(output, args.domain_id)
    print(f"Evidence directory: {output.resolve()}", flush=True)
    print(f"ROS domain: {args.domain_id}", flush=True)
    exit_code = 0
    try:
        test.run()
        test.results.append("OVERALL: PASS")
    except (Exception, KeyboardInterrupt) as error:
        test.results.append(f"OVERALL: FAIL ({type(error).__name__}: {error})")
        exit_code = 1
    finally:
        test.cleanup()
        summary = "\n".join(test.results) + "\n"
        (output / "summary.txt").write_text(summary, encoding="utf-8")
        print(test.results[-1], flush=True)
        print(f"Logs and summary: {output.resolve()}", flush=True)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
