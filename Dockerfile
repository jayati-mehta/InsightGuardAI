FROM node:22-slim AS build
WORKDIR /app
COPY package*.json ui.tsx ./
RUN npm ci && npm run build
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m reviewer && chown reviewer /app
COPY main.py .
COPY public/index.html public/
COPY --from=build /app/public/ public/
USER reviewer
CMD ["uvicorn","main:app","--host","0.0.0.0","--port","8000"]
