# The tool as hosted on Fly.io (D191): one container serving the app's pages and the
# analysis server at one address (api/serve.py). Built by `fly deploy` from this computer.

# 1. Build the app's pages. The build reads demo/ (the six library examples), so the
#    whole repository is copied in, less what .dockerignore leaves out.
FROM node:24-slim AS pages
WORKDIR /srv/lrt
COPY app/package.json app/package-lock.json app/
RUN cd app && npm ci --no-audit --no-fund
COPY . .
# The app asks the server for its data under /api, on its own address.
RUN cd app && VITE_API_BASE=/api npm run build

# 2. The server.
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv/lrt
COPY api/requirements.txt api/requirements.txt
RUN pip install --no-cache-dir -r api/requirements.txt
COPY . .
COPY --from=pages /srv/lrt/app/dist app/dist
RUN rm -rf app/node_modules
# var/ is the host's disk, mounted here at run time: the current-law corpus, stored
# official texts and the object store live on it and survive deploys.
CMD ["bash", "tools/start_hosted.sh"]
