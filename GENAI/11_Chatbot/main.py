"""Entry point, kept at the root so `uvicorn main:app --reload` still works.

The app itself is assembled in app/main.py -- this is only the handle.
"""

from app.main import app

__all__ = ["app"]

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
