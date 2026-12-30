# Gated Staging Deployment Guide (CLIMTEC Preview)

The TEC NSI Accelerator runs with Python 3.9+ stdlib only (zero pip dependencies) and binds to `127.0.0.1:8765` by default for offline laptop workshops.

To expose a gated preview for EC JRC and UNFCCC TEC Secretariat review (replacing the broken multi-level TLS hostname `nsi.projects.heat-international.de`), set the built-in environment gates:

## Environment Variables

| Variable | Example | Purpose |
|---|---|---|
| `NSI_HOST` | `0.0.0.0` | Bind address inside container / tunnel host |
| `PORT` | `8765` (or `8080` on Cloud Run) | HTTP listen port |
| `NSI_PUBLIC_HOST` | `nsi-preview.heat-international.de` | Comma-separated public hostnames added to Host/Origin allow-list |
| `NSI_ACCESS_ALLOWLIST` | `<reviewer1@example.org>,<reviewer2@example.org>` | Enforces Cloudflare Access `Cf-Access-Authenticated-User-Email` header match |
| `NSI_ACCESS_CODE` | *(shared out-of-band, never emailed)* | Enables `/login` HttpOnly cookie + `X-NSI-Access` header gate |
| `NSI_AI_URL` | *(unset by default)* | Optional OpenAI-compatible server-side AI endpoint; keep unset for deterministic mode |

## Option A: Single-Level Subdomain + Cloudflare Tunnel + Cloudflare Access Email OTP (Recommended)

1. Point a single-level DNS CNAME `nsi-preview.heat-international.de` to a Cloudflare Tunnel so Cloudflare Universal SSL covers it cleanly (avoids multi-level `*.projects.heat-international.de` TLS handshake failures).
2. Create a Cloudflare Zero Trust Access Application on `nsi-preview.heat-international.de` with **One-time PIN** policy allowing the 6 work emails above.
3. Run the container or local process with `NSI_PUBLIC_HOST=nsi-preview.heat-international.de` and `NSI_ACCESS_ALLOWLIST=...`.

## Option B: Docker / Google Cloud Run

```bash
docker build -t tec-nsi-preview .
docker run -p 8765:8765 \
  -e NSI_PUBLIC_HOST=nsi-preview.heat-international.de \
  -e NSI_ACCESS_CODE="<set-out-of-band>" \
  -v "$(pwd)/data/projects:/app/data/projects" \
  tec-nsi-preview
```

## Option C: Cloudflare Workers Static Assets (Active Staging Preview)

For a zero-server, always-on HTTPS preview gated by `NSI_ACCESS_CODE` (stored as a Wrangler secret, never in Git or email) and optional `NSI_ACCESS_ALLOWLIST`:

```bash
python3 scripts/build_cf_pages.py
wrangler secret put NSI_ACCESS_CODE
wrangler deploy
```

`scripts/build_cf_pages.py` exports the authoritative Python seed bundle (including `chile-water_resilience`) into `dist-pages/` and `functions/_seed_data.js` (gitignored). `worker/index.js` enforces `/login` + HttpOnly cookie / `X-NSI-Access` gating, redirects authenticated sessions to `/?logos=text`, and serves deterministic `/api/*` and `/export/*` routes without calling external AI services.

## External Call Safety Checklist (Chile 10 Dec Call)

- Open the editor with **`/editor?logos=text`** (or click **Text-only header** in the top bar) until UNFCCC (Bhava) and EC JRC (Karel) formally clear partner logo usage.
- Press **`P`** to activate **Projector Mode** (30% larger typography, minimal chrome).
- Select **Chile - Water resilience (CLIMTEC entry point)** (`chile-water_resilience`) and remind participants that all scores are editable **Example data** pending Chilean validation.
