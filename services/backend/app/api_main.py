from services.backend.app.api_app import app


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("services.backend.app.api_app:app", host="127.0.0.1", port=8000, reload=True)