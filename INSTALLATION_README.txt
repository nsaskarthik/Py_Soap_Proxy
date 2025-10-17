# Py SOAP Proxy Installation & Deployment Guide

## 1. Project Overview
The Py SOAP Proxy is a FastAPI-based service that proxies SOAP requests, exposes metrics, and serves a lightweight HTML dashboard. Configuration is now driven by JSON files, and the application can collect in-memory metrics when Prometheus is unavailable.

## 2. Prerequisites
- Python 3.10 or later (earlier versions may work but are not tested).
- `pip` for package installation.
- (Optional) A running Prometheus instance if you need live latency charts beyond the built-in in-memory metrics.

## 3. Getting the Source Code
```bash
# clone the repository (replace URL with your own remote if needed)
git clone <your-repo-url>
cd Py_Soap_Proxy
```

If you received the project as an archive, extract it and move into the project directory instead of cloning.

## 4. Create & Activate a Virtual Environment
Creating a virtual environment isolates project dependencies from global Python packages.

### Windows (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate
```

### macOS / Linux (bash, zsh, etc.)
```bash
python -m venv .venv
source .venv/bin/activate
```

## 5. Install Dependencies
With the virtual environment active, install the core dependencies:
```bash
pip install fastapi uvicorn[standard] httpx requests prometheus-client lxml signxml
```
If additional packages are introduced in the future, add them here or create a `requirements.txt` using `pip freeze > requirements.txt`.

## 6. Configuration Management
The application reads its runtime settings from `app/config/config.json`. Edit this file to match your environment (certificate paths, endpoint URLs, feature flags, etc.). When the server starts, it loads this JSON into the configuration service and exposes it via the `/config` API and `html/config.html` page. The config UI automatically adjusts to new keys you add to the JSON file.

## 7. Running the Application
### Using `uvicorn`
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Using the convenience entry point
```bash
python main.py
```
Both commands read configuration from `app/config/config.json` and start the FastAPI service.

## 8. Accessing the Web UI & APIs
- Swagger docs: `http://localhost:8000/docs`
- Home console: `http://localhost:8000/html/home.html`
- Metrics dashboard (charts): `http://localhost:8000/html/metrics.html`
- Configuration console: `http://localhost:8000/html/config.html`
- Prometheus metrics endpoint: `http://localhost:8000/metrics`

When Prometheus is not available, the application falls back to in-memory counters so the dashboard still displays recent counts, success percentages, and latency aggregates.

## 9. Optional Prometheus Integration
By default, the Prometheus client points to `http://prometheus:9090`. Override this by exporting `PROMETHEUS_URL` before launching the app:
```bash
# macOS / Linux
export PROMETHEUS_URL=http://localhost:9090
uvicorn main:app --reload

# Windows PowerShell
$env:PROMETHEUS_URL = "http://localhost:9090"
uvicorn main:app --reload
```

## 10. Running Tests / Linting
The project currently ships with a lightweight compile check:
```bash
python -m compileall app
```
Add your own unit tests or linting commands as needed.

## 11. Pushing Changes to GitHub or Another Remote
1. **Check your work**
   ```bash
   git status
   git diff
   ```
2. **Stage and commit**
   ```bash
   git add <files>
   git commit -m "Describe your change"
   ```
3. **Add a remote** (skip if already set)
   ```bash
   git remote add origin <your-remote-url>
   ```
4. **Push to the remote**
   ```bash
   git push -u origin <branch-name>
   ```

## 12. Downloading the Code Without Git
If you need a direct download from a machine where Git is unavailable, you have two options:
1. **From GitHub/GitLab UI** – Navigate to the repository page in your browser and use the "Download ZIP" button.
2. **Create an archive locally** – From an existing clone, run:
   ```bash
   git archive --format=zip HEAD -o py-soap-proxy.zip
   ```
   This produces `py-soap-proxy.zip`, which you can transfer to another machine.

## 13. Troubleshooting Tips
- Connection errors to Prometheus generally indicate an incorrect `PROMETHEUS_URL`; set it to a reachable host or rely on the in-memory metrics.
- Ensure the certificates referenced in `config.json` exist on disk when SAML signing is enabled.
- Use browser developer tools to inspect network calls if the dashboard charts appear empty.

Happy coding!
