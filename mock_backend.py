from fastapi import FastAPI
import uvicorn

app = FastAPI(title="Mock Backend 8001", version="1.0.0")

@app.get("/health")
async def health_check():
    return {"status": "ok", "port": 8001}

@app.get("/api/v1/users")
async def get_users():
    return [
        {"id": 1, "name": "Alice", "email": "alice@example.com"},
        {"id": 2, "name": "Bob", "email": "bob@example.com"}
    ]

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)
