# The recipe a host follows to build a computer that can run the Likhit server.
FROM python:3.12-slim

# ffmpeg reads and tidies uploaded recordings.
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# The libraries first: this slow step is then reused until they change.
COPY pyproject.toml constraints.txt ./
COPY engine engine
RUN pip install --no-cache-dir -c constraints.txt ".[server]"

# Then only what the server reads. No .env, no test cases, no notes.
COPY server server
COPY packs packs
COPY web web

# Run as an ordinary user, not the administrator.
RUN useradd --create-home likhit && chown -R likhit /app
USER likhit

# The host says which port to listen on, in PORT. The last two settings tell the server it sits
# behind the host's front door, so it knows visitors arrived over https.
CMD ["sh", "-c", "exec uvicorn server.app:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips '*'"]
