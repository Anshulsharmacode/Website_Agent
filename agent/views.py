from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import json
import uuid
import threading
import time
import os
from .loop import AgentLoop

import signal

# Global store for active agents (In-memory for prototype)
ACTIVE_RUNS = {}

def index(request):
    """Serve the simple frontend."""
    return render(request, "agent/index.html")

@csrf_exempt
@require_http_methods(["POST"])
def shutdown_server(request):
    """Shuts down the Django server and stops all active agents."""
    print("Received shutdown request. Stopping all agents...")
    
    # Stop all active agents first
    for run_id in list(ACTIVE_RUNS.keys()):
        try:
            agent_data = ACTIVE_RUNS.get(run_id)
            if agent_data:
                agent = agent_data["agent"]
                print(f"Stopping run {run_id}...")
                agent.stop()
                agent.status = "STOPPED"
                agent.save_history()
        except Exception as e:
            print(f"Error stopping agent {run_id}: {e}")
            
    def kill_process():
        time.sleep(1)
        print("Exiting process...")
        os.kill(os.getpid(), signal.SIGINT)
        
    threading.Thread(target=kill_process).start()
    return JsonResponse({"status": "shutdown_initiated"})

@csrf_exempt
@require_http_methods(["POST"])
def kill_docker_containers(request):
    """Stops all active agent containers and any orphaned agent containers."""
    print("Received request to kill all docker containers...")
    
    stopped_count = 0
    # 1. Stop known active agents
    for run_id in list(ACTIVE_RUNS.keys()):
        try:
            agent_data = ACTIVE_RUNS.get(run_id)
            if agent_data:
                agent = agent_data["agent"]
                print(f"Stopping active run {run_id} (status: {agent.status})...")
                agent.stop()
                agent.status = "STOPPED"
                agent.save_history()
                stopped_count += 1
        except Exception as e:
            print(f"Error stopping agent {run_id}: {e}")
    
    # 2. Force kill any remaining containers with name starting with "agent-"
    try:
        import subprocess
        # Find all running containers with names starting with "agent-"
        cmd = "docker ps -q --filter 'name=agent-' --filter 'status=running'"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        container_ids = result.stdout.strip().split('\n')
        
        for cid in container_ids:
            if cid:
                print(f"Force stopping container {cid}...")
                subprocess.run(f"docker stop {cid}", shell=True, capture_output=True)
                stopped_count += 1
                
    except Exception as e:
        print(f"Error force stopping containers: {e}")

    return JsonResponse({"status": "containers_stopped", "count": stopped_count})

def background_agent_runner(run_id, is_new_run=False):
    """
    Background function to continuously run the agent loop step by step.
    """
    if run_id not in ACTIVE_RUNS:
        return
        
    agent_data = ACTIVE_RUNS[run_id]
    agent = agent_data["agent"]
    
    if is_new_run:
        print(f"Initializing project for run {run_id}")
        try:
            agent.initialize_project()
        except Exception as e:
            print(f"Error initializing project: {e}")
            agent.add_assistant_message(f"Error initializing project: {e}")
            agent.status = "FAILED"
            agent.save_history()
            try:
                agent.stop()
            except:
                pass
            return # Stop here
    
    print(f"Starting background loop for run {run_id}")
    while agent.status == "RUNNING":
        try:
            agent.run_step()
            time.sleep(1) # Simple throttle to avoid busy looping too fast
        except Exception as e:
            print(f"Error in background loop for {run_id}: {e}")
            agent.status = "FAILED"
            break
            
    print(f"Background loop finished for run {run_id} with status {agent.status}")
    
    if agent.status in ["FAILED", "STOPPED"]:
        print(f"Run {run_id} ended ({agent.status}). Stopping container...")
        try:
            agent.stop()
        except Exception as e:
            print(f"Error stopping container: {e}")
    elif agent.status == "FINISHED":
        print(f"Run {run_id} finished successfully. Container left running for preview.")

def get_or_create_agent(run_id):
    """
    Retrieves an existing agent from memory or resurrects it from disk.
    """
    if run_id in ACTIVE_RUNS:
        return ACTIVE_RUNS[run_id]["agent"]
    
    workspace_path = os.path.abspath(os.path.join("workspace", run_id))
    if os.path.exists(workspace_path):
        # Resurrect
        agent = AgentLoop(run_id, workspace_path)
        
        # Store in memory
        ACTIVE_RUNS[run_id] = {
            "agent": agent,
            "thread": None
        }
        
        if agent.status == "RUNNING":
            thread = threading.Thread(target=background_agent_runner, args=(run_id,))
            thread.daemon = True
            thread.start()
            ACTIVE_RUNS[run_id]["thread"] = thread
            
        return agent
    
    return None

@csrf_exempt
@require_http_methods(["GET"])
def list_runs(request):
    """List all available runs (active + on disk)."""
    runs = []
    
    workspace_root = os.path.abspath("workspace")
    if os.path.exists(workspace_root):
        for entry in os.scandir(workspace_root):
            if entry.is_dir():
                run_id = entry.name
                history_path = os.path.join(entry.path, "chat_history.json")
                status = "UNKNOWN"
                last_message = ""
                timestamp = entry.stat().st_mtime
                
                if os.path.exists(history_path):
                    try:
                        with open(history_path, "r") as f:
                            data = json.load(f)
                            status = data.get("status", "UNKNOWN")
                            msgs = data.get("messages", [])
                            if msgs:
                                last_message = msgs[-1].get("content", "")[:50]
                    except:
                        pass
                
                runs.append({
                    "run_id": run_id,
                    "status": status,
                    "timestamp": timestamp,
                    "last_message": last_message
                })
    
    runs.sort(key=lambda x: x["timestamp"], reverse=True)
    return JsonResponse({"runs": runs})

@csrf_exempt
@require_http_methods(["POST"])
def start_run(request):
    try:
        run_id = str(uuid.uuid4())
        workspace_path = os.path.abspath(os.path.join("workspace", run_id))
        
        # Initialize the agent
        agent = AgentLoop(run_id, workspace_path)
        is_new_run = agent.is_new_run
        
        ACTIVE_RUNS[run_id] = {
            "agent": agent,
            "thread": None
        }
        
        return JsonResponse({
            "run_id": run_id,
            "status": agent.status,
            "workspace": workspace_path,
            "port": agent.port
        })
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def get_run_status(request, run_id):
    agent = get_or_create_agent(run_id)
    if not agent:
        return JsonResponse({"error": "Run not found"}, status=404)
    
    return JsonResponse({
        "run_id": run_id,
        "status": agent.status,
        "messages": agent.messages,
        "trajectory": agent.trajectory,
        "port": agent.port
    })

@csrf_exempt
@require_http_methods(["POST"])
def send_message(request, run_id):
    agent = get_or_create_agent(run_id)
    if not agent:
        return JsonResponse({"error": "Run not found"}, status=404)
        
    try:
        data = json.loads(request.body)
        message = data.get("message")
        
        if not message:
            return JsonResponse({"error": "Message is required"}, status=400)
            
        agent.add_user_message(message)
        
        # Don't auto-start. Just add message.
        # The user must call resume_run to start processing.
        
        return JsonResponse({"status": "message_added"})
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def pause_run(request, run_id):
    agent = get_or_create_agent(run_id)
    if not agent:
        return JsonResponse({"error": "Run not found"}, status=404)
    
    agent.status = "PAUSED"
    agent.save_history()
    return JsonResponse({"status": "paused"})

@csrf_exempt
@require_http_methods(["POST"])
def resume_run(request, run_id):
    agent = get_or_create_agent(run_id)
    if not agent:
        return JsonResponse({"error": "Run not found"}, status=404)
    
    if agent.status != "RUNNING":
        is_new_run = agent.is_new_run # Use the logic we just added to agent
        agent.status = "RUNNING"
        agent.save_history()
        
        run_data = ACTIVE_RUNS.get(run_id)
        # Ensure thread is running
        if not run_data:
            ACTIVE_RUNS[run_id] = {
                "agent": agent,
                "thread": None
            }
            run_data = ACTIVE_RUNS[run_id]

        if not run_data["thread"] or not run_data["thread"].is_alive():
            thread = threading.Thread(target=background_agent_runner, args=(run_id, is_new_run))
            thread.daemon = True
            thread.start()
            run_data["thread"] = thread
            
    return JsonResponse({"status": "resumed"})

@csrf_exempt
@require_http_methods(["POST"])
def stop_run(request, run_id):
    agent = get_or_create_agent(run_id)
    if not agent:
        return JsonResponse({"error": "Run not found"}, status=404)
    
    # If currently running, stop loop
    if agent.status == "RUNNING":
        agent.status = "STOPPED"
        agent.save_history()
        # The background loop will see status change and exit, then call stop()
    
    # Force stop anyway just to be sure
    try:
        agent.stop()
        agent.status = "STOPPED" # Ensure status is updated if not running
        agent.save_history()
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
    
    return JsonResponse({"status": "stopped"})
