import os
import subprocess
import time
import socket

def find_available_port(start_port=3000, max_attempts=100):
    for port in range(start_port, start_port + max_attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(('0.0.0.0', port))
                return port
            except OSError:
                continue
    raise IOError("Could not find an available port")

class Executor:
    def __init__(self, run_id, workspace_path, port=3000):
        self.run_id = run_id
        self.container_name = f"agent-{run_id}"
        self.workspace_path = os.path.abspath(workspace_path)
        self.port = port
        
        # Ensure workspace exists
        if not os.path.exists(self.workspace_path):
            os.makedirs(self.workspace_path)
            
    def start_container(self):
        """
        Starts a Docker container for this run with the workspace mounted.
        """
        # Check if container already exists
        check = subprocess.run(
            ["docker", "ps", "-a", "-q", "-f", f"name={self.container_name}"],
            capture_output=True, text=True
        )
        if check.stdout.strip():
            # If exists, ensure it's running
            subprocess.run(["docker", "start", self.container_name], check=False)
            return

        # Ensure image exists
        image_name = "agent-web-base:latest"
        try:
            subprocess.run(["docker", "image", "inspect", image_name], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except subprocess.CalledProcessError:
            print(f"Image {image_name} not found. Building...")
            # executor.py is in agent/ so project root is one up
            # But wait, executor.py is in /path/to/project/agent/executor.py
            # So dirname is /path/to/project/agent
            # dirname(dirname) is /path/to/project
            agent_dir = os.path.dirname(os.path.abspath(__file__))
            docker_context = os.path.join(agent_dir, "docker")
            
            print(f"Building image from {docker_context}...")
            if not os.path.exists(os.path.join(docker_context, "Dockerfile")):
                raise FileNotFoundError(f"Dockerfile not found at {docker_context}")

            try:
                subprocess.run(
                    ["docker", "build", "-t", image_name, "."],
                    cwd=docker_context,
                    check=True
                )
            except subprocess.CalledProcessError as e:
                print(f"Failed to build image: {e}")
                raise e

        print(f"Starting Docker container {self.container_name} on port {self.port}...")
        try:
            # PRD: docker run -dit --name agent-{run_id} ...
            # We map the dynamic host port to 3000 in the container
            subprocess.run([
                "docker", "run", "-dit",
                "--name", self.container_name,
                "-v", f"{self.workspace_path}:/workspace",
                "-w", "/workspace",
                "-p", f"{self.port}:3000", 
                "--memory=512m",
                "--cpus=1",
                image_name,
                "bash"
            ], check=True)
            
            time.sleep(2)
        except subprocess.CalledProcessError as e:
            print(f"Failed to start container: {e}")
            raise e

    def stop_container(self):
        subprocess.run(["docker", "stop", self.container_name], check=False)

    def is_container_running(self):
        try:
            result = subprocess.run(
                ["docker", "inspect", "-f", "{{.State.Running}}", self.container_name],
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip() == "true"
        except subprocess.CalledProcessError:
            return False

    def _resolve_path(self, path):
        full_path = os.path.abspath(os.path.join(self.workspace_path, path))
        if not full_path.startswith(self.workspace_path):
            raise ValueError(f"Access denied to path: {path}")
        return full_path

    def read_file(self, path):
        try:
            full_path = self._resolve_path(path)
            if not os.path.exists(full_path):
                return f"Error: File not found: {path}"
            with open(full_path, "r") as f:
                return f.read()
        except Exception as e:
            return f"Error reading file: {e}"

    def write_file(self, path, content):
        try:
            full_path = self._resolve_path(path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, "w") as f:
                f.write(content)
            return f"File written: {path}"
        except Exception as e:
            return f"Error writing file: {e}"

    def apply_patch(self, patch):
        patch_file = os.path.join(self.workspace_path, "temp.patch")
        with open(patch_file, "w") as f:
            f.write(patch)
        
        try:
            result = subprocess.run(
                ["patch", "-p0", "-i", "temp.patch"],
                cwd=self.workspace_path,
                capture_output=True,
                text=True
            )
            return f"Patch result:\n{result.stdout}\n{result.stderr}"
        except FileNotFoundError:
             return "Error: 'patch' command not found on host system."
        finally:
            if os.path.exists(patch_file):
                os.remove(patch_file)

    def bash(self, command, timeout=30):
        try:
            result = subprocess.run(
                ["docker", "exec", self.container_name, "bash", "-c", command],
                capture_output=True,
                text=True,
                timeout=timeout
            )
            return f"Exit Code: {result.returncode}\nStdout: {result.stdout}\nStderr: {result.stderr}"
        except subprocess.TimeoutExpired:
            return "Error: Command timed out."
        except Exception as e:
            return f"Error executing command in container: {e}"
