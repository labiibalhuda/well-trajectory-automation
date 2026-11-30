import webbrowser
import uvicorn

if __name__ == "__main__":
    try:
        webbrowser.open("http://127.0.0.1:8000")
    except Exception:
        pass
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=False)
