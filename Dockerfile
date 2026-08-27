# PayFlow Intelligence — single-container deploy (API + built SPA)
FROM python:3.11-slim

# Node.js is needed only to build the React frontend at image build time
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates gnupg \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy the whole repo (frontend/dist is built fresh below; node_modules excluded via .dockerignore)
COPY . .

# Build the frontend -> /app/frontend/dist (served by the API at runtime)
RUN cd frontend && npm install && npm run build

# Install backend dependencies
RUN pip install --no-cache-dir -r backend/requirements.txt

# Hugging Face Spaces injects $PORT (default 7860); keep a sane default for local runs
ENV PORT=7860
EXPOSE 7860

# Recreate demo data, then serve the API which also hosts the SPA
CMD ["sh", "-c", "cd backend && python seed_demo.py && uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
