from fastapi import FastAPI

app = FastAPI(title="feature-flag-service")


@app.get("/health")
def health():
    return {"status": "ok"}
