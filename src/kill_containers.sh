#!/bin/bash

CONTAINERS=("src-car-be-1" "src-car-fe-1")
echo "Initiating NUKE protocol for MechaTech containers..."

for NAME in "${CONTAINERS[@]}"; do
    PID=$(sudo docker inspect -f '{{.State.Pid}}' "$NAME" 2>/dev/null)
    if [ -n "$PID" ] && [ "$PID" -gt 0 ]; then
        echo "Targeting $NAME (Container PID: $PID)..."
        echo "  -> Executing Namespace Wipe..."
        sudo nsenter -t "$PID" --pid kill -9 -1 2>/dev/null
        SHIM_PID=$(ps -o ppid= -p "$PID" | tr -d ' ')
        if [ -n "$SHIM_PID" ] && [ "$SHIM_PID" -gt 1 ]; then
            echo "  -> Executing Shim Sniper (Shim PID: $SHIM_PID)..."
            sudo kill -9 "$SHIM_PID" 2>/dev/null
        fi
        echo "$NAME processes neutralized."
    else
        echo "No running PID found for $NAME."
    fi
    sudo docker rm -f "$NAME" >/dev/null 2>&1
done

echo "Clean-up complete. Fallout cleared."