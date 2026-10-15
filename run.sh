#!/usr/bin/env bash
set -e

echo "Starting Mock Backend servers..."
python mock_backend.py &
BACKEND_PID=$!

echo "Starting GateKeeper API Gateway..."
uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
GATEWAY_PID=$!

cleanup() {
    echo "Shutting down services..."
    kill $BACKEND_PID $GATEWAY_PID 2>/dev/null || true
    wait $BACKEND_PID $GATEWAY_PID 2>/dev/null || true
    echo "Shutdown complete."
}

trap cleanup EXIT INT TERM

wait
