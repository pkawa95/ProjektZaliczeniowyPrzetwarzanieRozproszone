# launcher.py
import subprocess
import time
import os
import sys

PYTHON = sys.executable  # aktualny interpreter


def main():
    services = [
        ("Auth Service",      [PYTHON, "-m", "uvicorn", "auth_service:app", "--host", "0.0.0.0", "--port", "8001"]),
        ("Task Service",      [PYTHON, "-m", "uvicorn", "task_service:app", "--host", "0.0.0.0", "--port", "8002"]),
        ("Log Service",       [PYTHON, "-m", "uvicorn", "log_service:app", "--host", "0.0.0.0", "--port", "8003"]),
        ("API Gateway",       [PYTHON, "-m", "uvicorn", "api_gateway:app", "--host", "0.0.0.0", "--port", "8000"]),
        ("Client Flask App",  [PYTHON, "client_app.py"]),
    ]

    processes = []

    print("Uruchamianie mikroserwisów...\n")
    for name, cmd in services:
        proc = subprocess.Popen(cmd)
        processes.append((name, proc, cmd))

    time.sleep(2)

    print("=== Uruchomione mikroserwisy ===")
    print("{:<20} {}".format("Serwis", "Szczegóły"))
    print("-" * 60)
    print("Auth Service          -> http://127.0.0.1:8001/docs")
    print("Task Service          -> http://127.0.0.1:8002/docs")
    print("Log Service           -> http://127.0.0.1:8003/docs")
    print("API Gateway           -> http://127.0.0.1:8000/docs")
    print("Client Flask App      -> http://127.0.0.1:5000/")
    print("-" * 60)
    print("Wciśnij CTRL+C aby zatrzymać wszystkie serwisy.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nZatrzymywanie serwisów...")
        for name, proc, _ in processes:
            proc.terminate()
        for _, proc, _ in processes:
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        print("Zakończono.")


if __name__ == "__main__":
    main()
