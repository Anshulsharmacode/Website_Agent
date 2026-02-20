import argparse
import os
import uuid
import time
import sys
from agent.loop import AgentLoop
from dotenv import load_dotenv

load_dotenv()

def main():
    parser = argparse.ArgumentParser(description="Run the AI Agent")
    parser.add_argument("--workspace", default="./workspace", help="Base workspace directory")
    args = parser.parse_args()

    # Check for API Key
    if not os.getenv("GEMINI_API_KEY"):
        print("Error: GEMINI_API_KEY not found in environment variables.")
        print("Please create a .env file with GEMINI_API_KEY=your_key")
        sys.exit(1)

    run_id = str(uuid.uuid4())
    workspace_path = os.path.join(args.workspace, run_id)
    
    print(f"Starting run {run_id}")
    print(f"Workspace: {workspace_path}")
    
    agent = AgentLoop(run_id, workspace_path)
    
    print("\nAgent ready. Type your instruction below.")
    print("Type 'exit' or 'quit' to stop.")
    
    try:
        while True:
            try:
                user_input = input("\nUser> ")
                if user_input.lower() in ["exit", "quit"]:
                    break
                
                if not user_input.strip():
                    continue

                agent.add_user_message(user_input)
                
                print("Agent thinking...")
                
                step_count = 0
                MAX_STEPS = 20 # Prevent infinite loops
                
                while agent.status == "RUNNING":
                    step_count += 1
                    if step_count > MAX_STEPS:
                        print("Warning: Max steps reached for this turn.")
                        break

                    # Execute one step
                    # This calls LLM, and if tool calls, executes them.
                    agent.run_step()
                    
                    # Check the last message added
                    if not agent.messages:
                        break
                        
                    last_msg = agent.messages[-1]
                    
                    if last_msg["role"] == "assistant":
                        content = last_msg.get('content', '')
                        tool_calls = last_msg.get('tool_calls')
                        
                        if tool_calls:
                            # Should not happen here if run_step executes tools immediately
                            # But if run_step implementation changes, this catches it
                            print(f"Assistant requested {len(tool_calls)} tools.")
                        else:
                            print(f"\nAssistant> {content}")
                            # Assistant replied with text only, turn complete.
                            break
                            
                    elif last_msg["role"] == "tool":
                        # Tool output was just added
                        print(f"[Tool {last_msg['name']} output]")
                        # Continue loop to let LLM see the output
                        pass
                    
                    time.sleep(0.5)

                if agent.status == "FINISHED":
                    print("Agent finished the task.")
                    # We can choose to continue or exit
                    # status=FINISHED usually means the run is done.
                    # Reset status to allow more interaction?
                    # agent.status = "RUNNING" 
                    break
                elif agent.status == "FAILED":
                    print("Agent failed.")
                    break
                    
            except KeyboardInterrupt:
                print("\nInterrupted by user.")
                break
            except Exception as e:
                print(f"An error occurred: {e}")
                break
    finally:
        agent.stop()

if __name__ == "__main__":
    main()
