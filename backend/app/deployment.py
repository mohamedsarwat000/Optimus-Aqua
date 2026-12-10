from fastapi import FastAPI

from app.main import app as backend

# The browser uses a relative API URL, so the same image works on any host.
app = FastAPI(lifespan=backend.router.lifespan_context)
app.mount("/api", backend)
app.mount("/", backend)
