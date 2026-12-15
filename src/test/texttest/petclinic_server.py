"""Starts and stops the PetClinic application for the Python test rigs ('web' and 'gui').

The application runs from the jar that 'gradlew bootJar' builds, on a free port of its own,
so that tests can run in parallel. Its log goes to petclinic.log in the sandbox, which isn't
compared: run with -keeptmp to read it.
"""

import os
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
READY_MESSAGE = "Started PetClinicApplication"
START_TIMEOUT = 120


def find_free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def find_java():
    java = shutil.which("java")
    if java:
        return java
    java_home = os.getenv("JAVA_HOME")
    if java_home:
        return str(Path(java_home) / "bin" / "java")
    sys.exit("Can't find Java: put it on the PATH or set JAVA_HOME")


def find_jar():
    jars = [jar for jar in (PROJECT_ROOT / "build" / "libs").glob("spring-petclinic-*.jar")
            if not jar.name.endswith("-plain.jar")]
    if len(jars) != 1:
        sys.exit(f"Expected one PetClinic jar in build/libs, found {len(jars)}: run 'gradlew bootJar'")
    return jars[0]


def start_petclinic(port, spring_arguments=()):
    # The application answers in the client's language when it says which (the browser's
    # Accept-Language), and in its default language otherwise: pinned here, so that it's
    # English on every machine.
    command = [find_java(), "-Duser.language=en", "-Duser.country=US", "-jar", str(find_jar()),
               f"--server.port={port}", "--server.address=127.0.0.1", *spring_arguments]
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
    ready = threading.Event()
    # Keep reading the log for as long as the application runs, so the pipe never fills up
    # and the log of a failed request is there to read.
    threading.Thread(target=copy_log, args=(process, ready), daemon=True).start()
    deadline = time.monotonic() + START_TIMEOUT
    while not ready.wait(0.5):
        if process.poll() is not None or time.monotonic() > deadline:
            stop_petclinic(process)
            sys.exit(f"PetClinic didn't start within {START_TIMEOUT} seconds: see petclinic.log")
    return process


def copy_log(process, ready):
    with open("petclinic.log", "w", encoding="utf-8") as log:
        for line in process.stdout:
            log.write(line)
            log.flush()
            if READY_MESSAGE in line:
                ready.set()


def stop_petclinic(process):
    process.terminate()
    try:
        process.wait(timeout=30)
    except subprocess.TimeoutExpired:
        process.kill()
