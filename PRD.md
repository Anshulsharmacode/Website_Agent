# Autonomous AI Website Agent Platform

## Full Product Requirements Document (PRD)

------------------------------------------------------------------------

# 1. Product Overview

Build a stateful autonomous coding agent platform capable of:

-   Running iterative LLM planning loops
-   Executing commands inside isolated Docker containers
-   Maintaining per-run filesystem state
-   Supporting start / pause / continue controls
-   Logging full execution trajectory
-   Serving generated website on localhost:3000
-   Providing chat UI with live preview

------------------------------------------------------------------------

# 2. System Architecture

Frontend (React UI) - Chat Panel - Website Preview (iframe
localhost:3000) - Run History

Backend (Django API) - Run Controller - Agent Loop Engine - Docker
Manager - Workspace Manager - Trajectory Logger

Infrastructure - Per-run Docker container - Mounted workspace folder -
Port 3000 exposed

------------------------------------------------------------------------

# 3. Phase 1 -- Django API + Run Control

## Objectives

Create REST backend managing agent lifecycle and loop execution.

## Endpoints

### POST /runs/start

Creates run_id (UUID), workspace, container, starts async loop.

Response: { "run_id": "uuid", "status": "running" }

### POST /runs/{id}/pause

Pauses loop execution safely.

### POST /runs/{id}/continue

Appends user message and resumes loop.

### GET /runs/{id}

Returns full trajectory: - LLM messages - Tool calls - Execution logs -
Status

## Data Models

Run: - id (uuid) - status (RUNNING \| PAUSED \| FINISHED \| FAILED) -
workspace_path - container_name - timestamps

Trajectory: - run_id - step_number - llm_input - llm_output -
tool_calls - tool_output - timestamp

------------------------------------------------------------------------

# 4. Phase 2 -- Docker Integration

## Container Strategy

Container per run: agent-{run_id}

Mount: Host: ./workspace/{run_id} Container: /workspace

Run command: docker run -dit --name agent-{run_id} -v
\$(pwd)/workspace/{run_id}:/workspace -p 3000:3000 --memory=512m
--cpus=1 node:20 bash

## Command Execution Policy

All commands executed via: docker exec agent-{run_id} bash -c
"{command}"

No host execution allowed.

## Failure Handling

If container crashes: - Mark run FAILED - Preserve workspace - Preserve
logs

------------------------------------------------------------------------

# 5. Phase 3 -- Agent Loop & Tools

## Tools

### read_file

Input: { "path": "relative/path" }

### write_file

Used only for new file creation.

### apply_patch (GitDiff-based replace editor)

Input: { "patch": "unified diff string" }

Rules: - Only modify files under /workspace - Reject path traversal -
Validate context lines before applying - Log additions and deletions

### bash

Input: { "command": "string" }

Executed inside Docker container only.

------------------------------------------------------------------------

# 6. Agent Loop Algorithm

while status == RUNNING: 1. Build context (context.md + trajectory +
file tree summary) 2. Call LLM 3. If tool call: execute tool log output
4. If finish signal: break 5. Handle pause/continue signals

------------------------------------------------------------------------

# 7. Termination Logic

Termination occurs when: - LLM signals completion - 3 consecutive
execution failures - Timeout exceeded - User manually stops

On completion: - Mark FINISHED - Preserve container (optional auto-stop
after idle)

------------------------------------------------------------------------

# 8. Website Runtime Standardization

Default port: 3000

Inside container: npm run dev -- --port 3000 --host 0.0.0.0

Docker exposes: -p 3000:3000

Backend health check: lsof -i :3000

------------------------------------------------------------------------

# 9. Phase 6 -- Frontend UI

Layout: Left 60%: iframe http://localhost:3000 Right 40%: Chat panel

Features: - Create new run - Pause / Continue - View trajectory - Run
history - Real-time polling

------------------------------------------------------------------------

# 10. Logging & Observability

Log: - Every LLM call - Every tool execution - Every Docker command -
Errors and retries

Provide: - Status dashboard - Container health - Failure diagnostics

------------------------------------------------------------------------

# 11. Security Requirements

-   No privileged Docker mode
-   Memory and CPU limits
-   Command whitelist
-   Workspace path restriction
-   Patch validation
-   Max execution timeout per command (30s)

------------------------------------------------------------------------

# 12. Future Enhancements

-   Auto Git commit after each patch
-   Diff viewer in UI
-   Rollback capability
-   Reverse proxy for multi-run scaling
-   Kubernetes orchestration
-   Remote Docker cluster support

------------------------------------------------------------------------

# 13. Final System Flow

User creates run → Backend creates workspace + container → Agent loop
starts → LLM writes files + runs commands → Website runs on
localhost:3000 → User pauses/continues → Agent completes → Logs
accessible

------------------------------------------------------------------------

END OF PRD
