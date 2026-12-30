# Grigoryans Flowers

Grigoryans Flowers is a single-vendor, multilingual online flower shop. The application combines a React storefront with a Django backend and a customized Django Admin panel. It also serves as a practical DevOps portfolio project for learning reproducible builds, automated testing, infrastructure management, and continuous delivery.

> **Project status:** application source, local build instructions, automated tests, and example Nginx/systemd deployment configuration are available. Docker, automated CI/CD, Kubernetes, infrastructure as code, and monitoring are planned next steps, not completed integrations.

## Features

- Storefront and product content in Armenian (HY), Russian (RU), and English (EN).
- Product categories, search, sorting, discounts, favorites, image galleries, and a shopping cart.
- Guest checkout or optional customer registration and order history.
- Delivery or store pickup, cash payment, and an optional manual hosted-payment workflow.
- Server-side order totals, inventory validation, duplicate submission protection, and stock restoration on cancellation.
- Customized administrative dashboard and product, inventory, order, and store settings management.
- Responsive layout, backend automated tests, and browser smoke tests.

## Technology Stack

| Component | Technology |
| --- | --- |
| Frontend | React 19, Vite 6, CSS |
| Backend | Python, Django 5.2, Gunicorn (WSGI) |
| Database | SQLite for local development; PostgreSQL supported for production |
| Static files | Django staticfiles, WhiteNoise, Nginx |
| Authentication | Django sessions and CSRF protection, same-origin JSON API |
| Testing | Django TestCase, Playwright, Chromium |
| Deployment examples | Nginx reverse proxy, systemd service, environment configuration |
| Version control | Git and GitHub |

## Architecture

The frontend is compiled into `frontend/dist/`. Django serves the storefront HTML and JSON API; in production, static assets are collected and served through the configured static-file layer. Nginx can serve static and media files directly and proxy other HTTP requests to Gunicorn. Gunicorn invokes the Django WSGI application, which accesses the database. Systemd manages the lifetime of the Gunicorn service in the example bare-metal deployment.

```mermaid
flowchart TD
    Client[Browser] --> Proxy[Nginx reverse proxy]
    Proxy -->|HTML and API requests| Gunicorn[Gunicorn WSGI server]
    Proxy -->|Static and media requests| Files[Static assets and media]
    Gunicorn --> Django[Django application]
    Django --> DB[(PostgreSQL or SQLite)]
    Systemd[systemd] -. manages .-> Gunicorn
```

The development server uses port `8000`; the Vite development server uses port `5173`. The production example binds Gunicorn to loopback (`127.0.0.1:8000`) and expects a trusted local reverse proxy. The diagram describes that example architecture, not a verified deployment of every planned DevOps component.

## Repository Structure

```text
grigoryansflowers/
├── backend/
│   ├── config/                 # Django settings, URL routing, and WSGI
│   ├── shop/                   # Models, API, business logic, migrations, tests
│   ├── templates/admin/        # Customized admin templates
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── src/                   # React components, translations, and styles
│   ├── public/                # Public assets, including demo artwork
│   ├── .nvmrc                 # Tested Node.js version
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
├── deploy/
│   ├── environment.example
│   ├── grigoryansflowers.service.example
│   └── nginx.example.conf
├── tests/
│   ├── browser_smoke.py
│   └── requirements.txt       # Browser-test dependencies
├── .gitignore
└── README.md
```

Generated or machine-specific directories (`frontend/dist/`, `frontend/node_modules/`, `backend/.venv/`, `backend/staticfiles/`) and local data (`backend/db.sqlite3`, `backend/media/`) are intentionally excluded from Git. Build artifacts are generated from source rather than committed. Private environment files must not be committed.

## Local Development

### Prerequisites

- Ubuntu/Linux or WSL 2 on Windows.
- Git and Python 3.10 or newer, including the `venv` module.
- Node.js, managed with NVM if possible. The tested version is recorded in `frontend/.nvmrc` (22.24.0 at the initial import).
- npm, included with Node.js.

If Python's virtual environment support is missing on Ubuntu, install the matching `python3-venv` package using the system package manager.

### 1. Clone the repository

```bash
git clone git@github.com:norayrlavandyan/grigoryansflowers.git
cd grigoryansflowers
```

If the repository is private, you need authorized access and a configured GitHub SSH key.

### 2. Build the frontend

From the repository root:

```bash
cd frontend
nvm install
nvm use
npm ci
npm run build
cd ..
```

NVM reads `.nvmrc`; `npm ci` installs dependencies using `package-lock.json`. The build generates `frontend/dist/`, which is required for Django to serve the storefront. If you do not use NVM, install the matching Node.js version using your preferred supported method.

### 3. Prepare Django

Use a local development shell without production database credentials. From the repository root:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
unset POSTGRES_DB POSTGRES_USER POSTGRES_PASSWORD POSTGRES_HOST POSTGRES_PORT DATABASE_URL
unset DJANGO_SECRET_KEY TRUST_LOCAL_PROXY DJANGO_CSRF_TRUSTED_ORIGINS
export DJANGO_DEBUG=1
export DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

When `POSTGRES_DB` is unset, the application uses `backend/db.sqlite3`. These environment changes are for the local development shell only. `seed_demo` adds six sample products with illustrative generated bouquet artwork, sample prices, and stock. It does not duplicate existing products; it does not reset modified inventory. Skip the command if you need an empty catalog. Replace demo products, photos, prices, and inventory before accepting real orders. Generated artwork is not evidence of actual products.

| URL | Purpose |
| --- | --- |
| http://127.0.0.1:8000/ | Storefront |
| http://127.0.0.1:8000/admin/ | Django Admin |
| http://127.0.0.1:8000/api/catalog/ | Catalog API |

Django's `runserver` is for development only. Do not expose it directly to the internet or an ngrok public tunnel. For a remote development machine, use a private SSH port forward, replacing the username and host with your authorized server's details:

```bash
ssh -L 8000:127.0.0.1:8000 user@server.example.com
```

Keep that SSH session open and access the local forwarded port. Do not change a working production SSH tunnel for this exercise.

### 4. Frontend development with hot reload

Keep Django running on `127.0.0.1:8000`. In another terminal, from the repository root:

```bash
cd frontend
nvm use
npm run dev
```

Visit http://127.0.0.1:5173/. Vite proxies the configured API, media, admin, and admin/static requests to Django. For a remote development machine, forward port `5173` privately as well. Rebuild with `npm run build` before testing the compiled storefront through Django.

## Configuration

The application reads its configuration from environment variables. See `deploy/environment.example` for example values. The application does not automatically load that example file.

| Variable | Purpose |
| --- | --- |
| `DJANGO_DEBUG` | `1` for local development, `0` for production |
| `DJANGO_SECRET_KEY` | Secret signing key; required for production |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated allowed hostnames |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated trusted origins, including scheme |
| `TRUST_LOCAL_PROXY` | Enable only behind a correctly configured, trusted TLS proxy |
| `POSTGRES_DB` | PostgreSQL database name; selects PostgreSQL when set |
| `POSTGRES_USER` | Database username |
| `POSTGRES_PASSWORD` | Database password |
| `POSTGRES_HOST` | Database host |
| `POSTGRES_PORT` | Database port (default 5432) |
| `PAYMENT_LINK_HOSTS` | Approved hosted-payment provider hostnames |

Use a private, appropriately permissioned configuration file or secret store in production. Never commit real credentials, private keys, secret environment files, databases, or customer data. No real access tokens or production credentials are required to run the application locally.

## Administration and Order Management

The admin dashboard provides new and recent orders, active products, low-stock information, and paid order totals for the last 30 days.

- **Categories:** multilingual names, display order, and availability.
- **Products:** multilingual names and descriptions, current and previous prices, inventory, main image, gallery, featured and active flags.
- **Orders:** customer contact and order contents, delivery or pickup, order status, and payment status.
- **Cancel selected orders & restore stock:** cancels an order and restores inventory once. For a paid order, confirm the refund through the payment provider before marking it refunded and cancelling it.
- **Store settings:** delivery fees and areas, pickup address, contact information, hero image, and the optional card-payment workflow.
- **Users and groups:** use separate staff accounts with only the necessary permissions. Reserve superuser access for authorized owners or administrators.

Order amounts are calculated on the backend rather than trusting prices submitted by the browser. New orders reduce stock, and repeated submissions with the same request ID return the same order. Guest customers can use their random order token to retrieve order status; the public order response does not include private contact details. Treat order tokens as private access links.

## Payment Workflow and Limitations

Cash checkout is supported. The card option is disabled by default and must only be enabled after arranging an authorized hosted-payment provider.

The current manual flow is:

1. A customer selects the card option and an unpaid order is created.
2. An administrator reviews it and adds the approved provider's HTTPS payment URL to `payment_url`.
3. The customer opens the link from the order status page.
4. The administrator independently verifies payment and marks the order paid.

Set `PAYMENT_LINK_HOSTS` to explicitly approved provider hosts. The application does not collect card information. Automated payment-provider APIs, webhooks, payment verification, SMS notifications, and email notifications are not implemented. Do not present this as a completed payment gateway integration.

## Testing

### Backend tests

In a local development environment with the virtual environment active, from the repository root:

```bash
cd backend
python manage.py check
python manage.py test
cd ..
```

The backend suite tests the catalog, guest checkout, server-side pricing, stock validation, idempotency, delivery and pickup, pending card orders, cancellation and stock restoration, account registration and order history, CSRF protection, and the admin dashboard. Django creates a dedicated test database; use development settings, not production database credentials.

### Browser smoke tests (Playwright)

**Warning:** this script creates an actual test order and modifies inventory in the target database. Run it only against an isolated, disposable development database. Never run it against a production server or real customer data. The script is hard-coded to `http://127.0.0.1:8000/` and disables the Chromium sandbox for the local smoke test, so do not use it to browse untrusted sites.

From the repository root, after building the frontend and preparing the Python virtual environment:

```bash
source backend/.venv/bin/activate
python -m pip install -r tests/requirements.txt
python -m playwright install --with-deps chromium
```

The last command installs Chromium and its Linux system dependencies; it may request elevated permissions for system packages. The Playwright version is kept in the test requirements file rather than the production backend requirements.

Create a disposable copy of the committed source with its own SQLite database. Run these commands from the repository root in the terminal that will host the test server:

```bash
PROJECT_ROOT="$PWD"
SMOKE_DIR=$(mktemp -d)
git archive HEAD | tar -x -C "$SMOKE_DIR"
cp -a frontend/dist "$SMOKE_DIR/frontend/"
cd "$SMOKE_DIR/backend"
source "$PROJECT_ROOT/backend/.venv/bin/activate"
unset POSTGRES_DB POSTGRES_USER POSTGRES_PASSWORD POSTGRES_HOST POSTGRES_PORT DATABASE_URL
unset DJANGO_SECRET_KEY TRUST_LOCAL_PROXY DJANGO_CSRF_TRUSTED_ORIGINS
export DJANGO_DEBUG=1
export DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
python manage.py shell -c "from django.conf import settings; print(settings.DATABASES['default']['ENGINE']); print(settings.DATABASES['default']['NAME'])"
```

Confirm the engine is SQLite and the database path is inside `SMOKE_DIR` before proceeding. Ensure port `8000` is free, then run:

```bash
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8000 --noreload
```

In a second terminal, return to the original repository root (not the disposable copy):

```bash
source backend/.venv/bin/activate
python tests/browser_smoke.py
```

The script checks the catalog, Armenian/English/Russian translations, cart, guest checkout, unpaid order confirmation, mobile layout, and browser errors. Screenshots are written to `/tmp/gf_desktop.png`, `/tmp/gf_order.png`, and `/tmp/gf_mobile.png` for local troubleshooting. A successful run prints `PASS`. If a custom Chromium installation is needed, the optional `CHROMIUM_EXECUTABLE` environment variable can supply its path. Stop the temporary Django server with `Ctrl+C` when finished.

## Deployment on Ubuntu Server

The `deploy/` directory contains **examples**, not a fully automated installer or verified production configuration. Adapt them to the actual server paths, service account, hostnames, TLS arrangement, and permissions. Do not overwrite a working server configuration blindly.

Before accepting real traffic:

1. Replace demo product artwork, prices, inventory, and contact information. Configure delivery, refund, and privacy policies.
2. Build the frontend from the intended Git revision and use PostgreSQL for real orders. Create a least-privilege database account and protect its credentials.
3. Configure `DJANGO_DEBUG=0`, appropriate allowed hosts and CSRF origins, and a strong unique secret. Generate a secret privately, for example with `python -c 'import secrets; print(secrets.token_urlsafe(50))'`.
4. Under the intended deployment environment and service account, run `python manage.py migrate`, `python manage.py collectstatic --noinput`, and `python manage.py check --deploy`. Review and resolve applicable deployment-check warnings. Back up data before migrations; do not accidentally use SQLite instead of the production database.
5. Run Gunicorn on loopback. Adapt the example systemd unit to the real install path and service user. Check its status and logs.
6. Configure Nginx to serve collected static assets and uploaded media without executing uploads, and proxy application requests to Gunicorn. Configure trusted HTTPS access. Preserve the actual HTTPS scheme in proxy headers; enable `TRUST_LOCAL_PROXY` only when the proxy overwrites untrusted forwarded headers correctly. The example's fixed HTTPS header is suitable only for verified HTTPS-only upstream access.
7. Restrict public admin access and configure login and checkout rate limits. If a tunnel or another proxy is in front of Nginx, verify trusted client-IP forwarding before relying on IP-based rate limits.
8. Validate Nginx configuration with `sudo nginx -t` before reloading. If ngrok is used, forward public HTTP/HTTPS to the intended Nginx listener rather than a Django development server. Do not modify an unrelated SSH tunnel.
9. Maintain database and media backups, test recovery, apply OS and dependency security updates, and review application logs.

Useful service inspection commands, after adapting and installing the example unit:

```bash
sudo systemctl status grigoryansflowers --no-pager
sudo journalctl -u grigoryansflowers -n 50 --no-pager
sudo nginx -t
```

These commands inspect services and validate configuration; they do not perform a deployment. Keep the working manual deployment separate from any future staging environment and automated deployment until a migration and rollback plan has been tested.

## Git Workflow

Development takes place on task-specific branches. Keep `main` stable, review changes in a pull request, and use descriptive commits that represent one logical change.

```bash
git switch main
git pull --ff-only origin main
git switch -c feature/example-change
# Make and test the intended change.
git add path/to/changed-file
git diff --cached
git commit -m "feat: describe the change"
git push -u origin feature/example-change
```

Open a pull request targeting `main` and verify changes before merging. Conventional Commit prefixes such as `feat`, `fix`, `test`, `docs`, `build`, `ci`, and `chore` make the history easier to understand. Automated checks and branch protection will be configured as part of the DevOps work; they are not yet guaranteed by this repository.

## DevOps Roadmap

The application is the starting point for a hands-on deployment and operations project. The following phases are planned, with each introduced through separate, reviewable changes:

| Phase | Planned work |
| --- | --- |
| Containerization | Dockerfiles, reproducible frontend and backend images, Docker Compose, PostgreSQL, persistent storage |
| Continuous integration | GitHub Actions for checks, tests, builds, security scanning, and versioned images in GHCR |
| Continuous delivery | Jenkins for controlled deployments, verification, and rollback |
| Infrastructure as code | Terraform for supported infrastructure resources; Ansible for host configuration |
| Orchestration | Lightweight K3s Kubernetes, Helm, separated staging and production environments |
| Observability | Prometheus metrics, Grafana dashboards, Alertmanager, and service health checks |
| GitOps | Evaluate Argo CD as the deployment controller without competing independently with Jenkins for the same resources |
| Reliability and security | Secret management, backup and restore tests, least privilege, rollback, and operational documentation |

A single-node home server is suitable for learning and small deployments; it does not provide physical high availability. The architecture and resource limits will be adjusted to the available hardware. Application delivery, security, and reliability take priority over adding tools merely to increase the technology count.
