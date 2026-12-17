# Deployment

The public site is **https://electrogold.ir**.
In this project, **deploy/deployment always means publishing to the live production site** at that URL—not starting a local development server or preview.

## How it works

Development happens on **`main`**. Pushing to `main` does **not** deploy anything.

To deploy, push (or merge) to the **`deploy`** branch. A GitHub Action (`.github/workflows/deploy.yml`) SSHes into the server `reza` and runs `~/inverter-website/scripts/deploy.sh`, which:

1. Resets the server checkout to `origin/deploy` and exports `GIT_SHA` (short commit sha).
2. Frontend: `npm ci` + `npm run build`, then restarts Next.js on **port 3500**.
3. Backend: `uv sync`, runs migrations, then restarts gunicorn on **port 8010**.
4. Syncs the curated site content with `uv run python manage.py seed --no-demo` (no demo accounts).
5. Health-checks both services.

```bash
# release: move main to deploy
git push origin main:deploy
```

## Verifying a deploy

Both services expose the short commit sha of the repo they are running:

```bash
curl https://electrogold.ir/api/version   # {"version":"<sha>"}
```

The frontend version comes from the `GIT_SHA` env passed to `next start`; the backend runs `git rev-parse --short HEAD` (or the `GIT_SHA` env if set). Both return `{"version": "<sha>"}` from the same repo.

## Notes

- `GET /api/version/` on either service returns the short commit sha it is running.
- The server hosts other projects (e.g. a Medusa storefront on port 8000, `storefront.service`). The deploy script only touches this project's processes — never the others.
- Access is via a dedicated SSH key (`id_ed25519_github_actions` on the server) stored as the `SSH_PRIVATE_KEY` GitHub secret, alongside `SSH_HOST`, `SSH_USER` (`hariri`), `SSH_PORT` (9011).
- Manual deploys: GitHub → Actions → **Deploy** → *Run workflow*.
