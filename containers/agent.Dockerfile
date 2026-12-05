FROM --platform=linux/arm64 python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY reference/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY BackEnd/AgentLoop /app/BackEnd/AgentLoop
EXPOSE 8080
CMD ["python", "-m", "BackEnd.AgentLoop.agentcore_entry"]
