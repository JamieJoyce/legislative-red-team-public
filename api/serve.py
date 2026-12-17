"""The tool as one web server, the way it runs when hosted (D191).

Locally the app's pages come from Vite on one port and the analysis server
(`web.py`) answers on another. Hosted, one server does both, at one address:

    /api/...   the analysis server, unchanged: `web.app` mounted under /api
    /assets/.. the built app's files (`app/dist`, made by `npm run build`)
    anything else  the built app's index.html, so an address such as
               /library/demo-efta or /knowledge/method opens that page

Why a prefix. The app's own pages and the server's routes share names
(/library, /knowledge), so without one a reader opening /knowledge would get
the server's JSON instead of the page. The app is built with
VITE_API_BASE=/api so its requests go there.

Why one address. The sign-in cookie only travels to the site that set it. With
the pages and the server on one address it always reaches the server, and no
cross-site permission (CORS) is involved at all.

The analysis server's own start and stop (opening the database, starting its
worker threads) is run here, because a mounted app's lifespan is not run by
the app that mounts it.

Run it with:  uvicorn serve:app --host 0.0.0.0 --port $PORT  (from api/)
"""
import contextlib
import os

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

import web

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.environ.get('LRT_APP_DIST') or os.path.join(ROOT, 'app', 'dist')


@contextlib.asynccontextmanager
async def lifespan(_app):
    async with web.lifespan(web.app):
        yield


# What every reply tells the browser (the launch security review, roadmap M6 step 2):
# HTTPS only; never guess a file's type; never shown inside another site's frame;
# send only the site's own address onward; no camera, microphone or location.
# No rule limits scripts or styles: the built app needs none beyond its own files,
# and a stricter policy is left for a review that tests every page with it.
SECURITY_HEADERS = {
    'Strict-Transport-Security': 'max-age=31536000',
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'DENY',
    'Content-Security-Policy': "frame-ancestors 'none'; base-uri 'self'; object-src 'none'; form-action 'self'",
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
}

# The analysis server's generated route listing is for development only.
DEV_ONLY = {'/docs', '/docs/oauth2-redirect', '/redoc', '/openapi.json'}


class SecurityHeaders:
    """Adds SECURITY_HEADERS to every reply as it starts. Plain ASGI rather than
    Starlette's BaseHTTPMiddleware, so an analysis's live event stream passes
    through untouched."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)

        async def start(message):
            if message['type'] == 'http.response.start':
                have = {k.lower() for k, _ in message.get('headers', [])}
                extra = [(k.lower().encode('latin-1'), v.encode('latin-1'))
                         for k, v in SECURITY_HEADERS.items() if k.lower().encode('latin-1') not in have]
                message = dict(message, headers=list(message.get('headers', [])) + extra)
            await send(message)

        return await self.app(scope, receive, start)


def build(dist=DIST):
    """The combined server, serving the built app from `dist`."""
    site = FastAPI(title='Legislative Red Team', lifespan=lifespan,
                   docs_url=None, redoc_url=None, openapi_url=None)
    web.app.router.routes[:] = [r for r in web.app.router.routes
                                if getattr(r, 'path', None) not in DEV_ONLY]
    site.mount('/api', web.app)
    site.add_middleware(SecurityHeaders)
    index = os.path.join(dist, 'index.html')
    assets = os.path.join(dist, 'assets')
    if os.path.isdir(assets):
        site.mount('/assets', StaticFiles(directory=assets), name='assets')

    @site.get('/{path:path}', include_in_schema=False)
    def page(path: str):
        # A file the build put at the top level (the logo, the icon) is served
        # as itself; every other address is a page of the app.
        if path:
            candidate = os.path.normpath(os.path.join(dist, path))
            if candidate.startswith(os.path.normpath(dist) + os.sep) and os.path.isfile(candidate):
                return FileResponse(candidate)
        if not os.path.isfile(index):
            return JSONResponse({'detail': 'The app is not built: run npm run build in app/.'},
                                status_code=503)
        # index.html names the hashed asset files of this build, so it must
        # never be cached past a deploy.
        return FileResponse(index, headers={'Cache-Control': 'no-cache'})

    return site


app = build()
