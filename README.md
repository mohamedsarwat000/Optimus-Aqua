# Optimus-Aqua

## Docker live demo

Build the Flutter web frontend and Python backend into one image:

```powershell
docker build -t optimus-aqua .
```

Create a backend environment file with `OPENAI_BASE_URL`, `OPENAI_API_KEY`
and `OPENAI_MODEL`, then run:

```powershell
docker run --rm -p 8000:8000 --env-file backend/.env -e DATABASE_PATH=/data/farm.db -v optimus-aqua-data:/data optimus-aqua
```

Open http://localhost:8000. The frontend and API share the same origin, and
the named volume persists the SQLite database across container restarts.
For a cloud deployment, expose port `8000` or set the `PORT` environment
variable to the port provided by the host. Configure the three model settings
as deployment secrets and attach persistent storage at `/data`.

`OPENAI_BASE_URL` must be reachable from the container. A provider running at
`localhost:20128` on your computer is not reachable through that address
inside the container. For a local Docker Desktop demo, use
`http://host.docker.internal:20128/v1` if the provider permits connections
from Docker. A hosted demo needs an accessible model provider or a separately
hosted model gateway.
