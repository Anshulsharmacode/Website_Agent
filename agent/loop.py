from .llm import generate_response
from .tools import TOOLS
from .executor import Executor, find_available_port
import json
import os
import time

SYSTEM_PROMPT = """You are an expert Frontend Designer and Developer.
You are running in a Docker container with access to a workspace.
A Next.js project has been pre-initialized for you in the workspace.
The development server is already running on port 3000 (accessible via localhost).
Your goal is to build beautiful, functional web interfaces based on the user's request.
You have access to tools: read_file, write_file, apply_patch, bash.
Always use the 'bash' tool to run commands (npm install, etc.) if needed, but the server is already running.
If you need to install new dependencies, run 'npm install <package>' and the server will auto-restart.
To finish the task, output 'TERMINATE'."""

class AgentLoop:
    def __init__(self, run_id, workspace_path, port=None):
        self.run_id = run_id
        self.workspace_path = workspace_path
        self.history_path = os.path.join(workspace_path, "chat_history.json")
        
        self.messages = []
        self.trajectory = []
        self.status = "PAUSED"
        self.port = port
        self.is_new_run = False
        
        # Load existing history if available
        if os.path.exists(self.history_path):
            self.load_history()
        
        # If no port yet, find one
        if self.port is None:
            self.port = find_available_port(3000)

        # Initialize executor with assigned port
        self.executor = Executor(run_id, workspace_path, port=self.port) 

        # Ensure container is running (only if not explicitly stopped)
        if self.status != "STOPPED":
            try:
                self.executor.start_container()
            except Exception as e:
                self.status = "FAILED"
                if not self.messages or self.messages[-1].get("content") != f"Error starting container: {e}":
                    self.add_assistant_message(f"Error starting container: {e}")

        # Initialize with system prompt if empty
        if not self.messages:
            self.messages.append({"role": "system", "content": SYSTEM_PROMPT})
            self.save_history()
        
        # A run is "new" (needs initialization) if it has no assistant messages yet
        self.is_new_run = not any(m.get("role") == "assistant" for m in self.messages)

    def save_history(self):
        data = {
            "messages": self.messages,
            "trajectory": self.trajectory,
            "status": self.status,
            "port": self.port
        }
        with open(self.history_path, "w") as f:
            json.dump(data, f, indent=2)

    def load_history(self):
        try:
            with open(self.history_path, "r") as f:
                data = json.load(f)
                self.messages = data.get("messages", [])
                self.trajectory = data.get("trajectory", [])
                self.status = data.get("status", "FINISHED")
                self.port = data.get("port")
        except Exception as e:
            print(f"Error loading history: {e}")

    def add_user_message(self, content):
        msg = {"role": "user", "content": content}
        self.messages.append(msg)
        self.trajectory.append(msg)
        self.save_history()

    def add_assistant_message(self, content, tool_calls=None):
        if content is None:
            content = ""
        msg = {"role": "assistant", "content": content}
        if tool_calls:
            msg["tool_calls"] = tool_calls
        self.messages.append(msg)
        self.trajectory.append(msg)
        self.save_history()

    def add_tool_output(self, tool_call_id, name, output):
        msg = {
            "role": "tool",
            "tool_call_id": tool_call_id,
            "name": name,
            "content": output
        }
        self.messages.append(msg)
        self.trajectory.append(msg)
        self.save_history()

    def initialize_project(self):
        """
        Sets up the Next.js project and starts the dev server.
        The Docker image (agent-web-base) now handles this via entrypoint.sh.
        We just need to wait a moment to ensure it's up.
        """
        # We wait a bit to ensure the container entrypoint has finished setup
        # and the server is responsive.
        time.sleep(5) 
        
        if not self.executor.is_container_running():
            print(f"Container {self.executor.container_name} failed to start or exited early.")
            raise RuntimeError("Project build/initialization failed. Container exited.")

    def stop(self):
        """
        Stops the agent and cleans up resources (docker container).
        """
        if self.executor:
            print(f"Stopping container for run {self.run_id}...")
            self.executor.stop_container()

    def run_step(self):
        if self.status != "RUNNING":
            return

        # Check if we should wait for user input
        if self.messages and self.messages[-1]["role"] == "assistant":
            if not self.messages[-1].get("tool_calls"):
                return

        try:
            # Call LLM
            response = generate_response(self.messages, tools=TOOLS)
            message = response.choices[0].message
            
            content = message.content
            tool_calls = message.tool_calls

            # Convert tool_calls to serializable dicts
            tool_calls_data = None
            if tool_calls:
                tool_calls_data = []
                for tc in tool_calls:
                    if hasattr(tc, 'model_dump'):
                        tool_calls_data.append(tc.model_dump())
                    elif hasattr(tc, 'dict'):
                        tool_calls_data.append(tc.dict())
                    elif isinstance(tc, dict):
                        tool_calls_data.append(tc)
                    else:
                        tool_calls_data.append({
                            "id": tc.id,
                            "type": tc.type,
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments
                            }
                        })

            self.add_assistant_message(content, tool_calls_data)

            if tool_calls:
                for tool_call in tool_calls:
                    function_name = tool_call.function.name
                    try:
                        function_args = json.loads(tool_call.function.arguments)
                    except json.JSONDecodeError:
                        function_args = {}
                    
                    if function_name == "read_file":
                        output = self.executor.read_file(function_args.get("path"))
                    elif function_name == "write_file":
                        output = self.executor.write_file(function_args.get("path"), function_args.get("content"))
                    elif function_name == "apply_patch":
                        output = self.executor.apply_patch(function_args.get("patch"))
                    elif function_name == "bash":
                        output = self.executor.bash(function_args.get("command"))
                    else:
                        output = f"Error: Unknown tool {function_name}"

                    self.add_tool_output(tool_call.id, function_name, str(output))
            else:
                if content and "TERMINATE" in content:
                    self.status = "FINISHED"
                    self.save_history()

        except Exception as e:
            print(f"Error in loop: {e}")
            self.status = "FAILED"
            self.save_history()
