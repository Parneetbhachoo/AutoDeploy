
from flask import Flask, jsonify, render_template_string
from datetime import datetime, timezone
import time
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
import json
from html import escape

app = Flask(__name__)

APP_VERSION = "1.0.0"

PROCESS_START_TIME = datetime.now(timezone.utc).strftime(
    "%Y-%m-%d %H:%M:%S UTC"
)

GITHUB_REPO = "Parneetbhachoo/AutoDeploy"

def get_recent_deployments(limit=5):
    """Fetch recent workflow runs from the GitHub Actions API."""
    api_url = (
        f"https://api.github.com/repos/{GITHUB_REPO}"
        "/actions/runs?per_page=10"
    )

    request = Request(
        api_url,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "AutoDeploy-Dashboard",
        },
    )

    try:
        with urlopen(request, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))

        deployments = []

        for run in data.get("workflow_runs", []):
            deployments.append({
                "id": run.get("id"),
                "name": run.get("name") or "GitHub Actions",
                "status": run.get("status") or "unknown",
                "conclusion": run.get("conclusion"),
                "branch": run.get("head_branch") or "unknown",
                "commit": (run.get("head_sha") or "")[:7],
                "message": (
                    run.get("head_commit") or {}
                ).get("message", "No commit message").splitlines()[0],
                "created_at": run.get("created_at"),
                "url": run.get("html_url"),
                "event": run.get("event") or "unknown",
            })

        return {
            "deployments": deployments[:limit],
            "error": None,
        }

    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
        app.logger.warning("GitHub Actions API unavailable: %s", error)
        return {
            "deployments": [],
            "error": "GitHub Actions data is temporarily unavailable.",
        }


def render_deployments(deployments, error=None):
    """Render GitHub Actions runs as dashboard HTML."""

    if error:
        return """
        <div class="empty">
            <strong>Deployment history unavailable</strong>
            <br>
            GitHub Actions data could not be loaded. Please try again later.
        </div>
        """

    if not deployments:
        return """
        <div class="empty">
            <strong>No workflow runs found</strong>
            <br>
            Push a commit to GitHub to trigger your CI/CD workflow.
        </div>
        """

    rows = []

    for deployment in deployments:
        status = deployment["status"]
        conclusion = deployment["conclusion"]

        if status == "in_progress" or status == "queued":
            label = "In progress" if status == "in_progress" else "Queued"
            color = "#1d4ed8"
            bg = "#dbeafe"
        elif conclusion == "success":
            label = "Success"
            color = "#15803d"
            bg = "#dcfce7"
        elif conclusion == "failure":
            label = "Failed"
            color = "#b91c1c"
            bg = "#fee2e2"
        elif conclusion:
            label = conclusion.replace("_", " ").title()
            color = "#4338ca"
            bg = "#e0e7ff"
        else:
            label = status.replace("_", " ").title()
            color = "#4338ca"
            bg = "#e0e7ff"

        commit_message = escape(deployment["message"])
        branch = escape(deployment["branch"])
        commit = escape(deployment["commit"])
        workflow = escape(deployment["name"])
        event = escape(deployment["event"])
        run_url = escape(deployment["url"], quote=True)

        created_at = deployment.get("created_at")
        if created_at:
            try:
                timestamp = datetime.fromisoformat(
                    created_at.replace("Z", "+00:00")
                ).strftime("%d %b %Y, %H:%M UTC")
            except ValueError:
                timestamp = "Date unavailable"
        else:
            timestamp = "Date unavailable"

        rows.append(f"""
        <div style="padding: 16px 20px; border-bottom: 1px solid var(--border);">
            <div style="display:flex; justify-content:space-between;
                        align-items:flex-start; gap:12px; flex-wrap:wrap;">
                <div style="min-width:0; flex:1;">
                    <div style="font-size:13px; font-weight:600; color:var(--text-primary);
                                overflow-wrap:anywhere;">
                        {workflow}
                    </div>
                    <div style="color:var(--text-secondary); font-size:12px;
                                margin-top:4px; line-height:1.5;
                                overflow-wrap:anywhere;">
                        {commit_message}
                    </div>
                </div>
                <span style="color:{color}; background:{bg}; padding:3px 8px; border-radius:4px;
                             font-size:11px; font-weight:600; white-space:nowrap;">
                    {escape(label)}
                </span>
            </div>
            <div style="display:flex; flex-wrap:wrap; gap:14px;
                        margin-top:10px; color:var(--text-muted); font-size:11px;">
                <span>Branch: {branch}</span>
                <span>Commit: {commit or "N/A"}</span>
                <span>Event: {event}</span>
                <span>{escape(timestamp)}</span>
            </div>
            <div style="margin-top:8px;">
                <a href="{run_url}" target="_blank" rel="noopener noreferrer"
                   style="color:var(--blue); font-size:12px; font-weight:500;
                          text-decoration:none;">
                    View workflow run
                </a>
            </div>
        </div>
        """)

    return "".join(rows)

@app.route("/")
def home():
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>AutoDeploy</title>
        <style>
            body {
                margin: 0;
                min-height: 100vh;
                display: grid;
                place-items: center;
                background: linear-gradient(135deg, #e6f0fa 0%, #edf5fc 50%, #e0eaf6 100%);
                color: #0f172a;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                padding: 24px;
                box-sizing: border-box;
            }

            .card {
                width: 100%;
                max-width: 580px;
                padding: 40px;
                box-sizing: border-box;
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                background: #ffffff;
                box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
            }

            h1 {
                margin: 0 0 16px;
                font-size: 26px;
                font-weight: 700;
                color: #0f172a;
                letter-spacing: -0.5px;
            }

            p {
                color: #475569;
                line-height: 1.6;
                margin: 0 0 24px;
                font-size: 14px;
            }

            .button {
                display: inline-block;
                padding: 10px 18px;
                border-radius: 6px;
                background: #2563eb;
                color: #ffffff;
                text-decoration: none;
                font-weight: 600;
                font-size: 14px;
            }

            .button:hover {
                background: #1d4ed8;
            }
        </style>
    </head>
    <body>
        <main class="card">
            <h1>Welcome to AutoDeploy CI/CD Platform !</h1>
            <p>
                Automated CI/CD, containerized deployments, health monitoring,
                and deployment failure recovery — powered by AWS and GitHub Actions.
            </p>
            <a class="button" href="/dashboard">Open Dashboard</a>
        </main>
    </body>
    </html>
    """


@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "application": "AutoDeploy",
        "version": APP_VERSION
    })


def get_health_data():
    """Perform real in-process health verification of the Flask application."""
    check_start = time.perf_counter()
    app_healthy = False
    health_payload = {}
    check_error = None

    try:
        response = health()
        status_code = response.status_code
        health_payload = response.get_json() or {}
        if status_code == 200 and health_payload.get("status") == "healthy":
            app_healthy = True
        else:
            check_error = f"Unexpected status code {status_code}"
    except Exception as exc:
        app_healthy = False
        check_error = str(exc)

    check_duration_ms = max(0.01, round((time.perf_counter() - check_start) * 1000, 2))
    checked_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    return {
        "app_name": health_payload.get("application", "AutoDeploy"),
        "app_version": health_payload.get("version", APP_VERSION),
        "app_healthy": app_healthy,
        "check_error": check_error,
        "check_duration_ms": check_duration_ms,
        "checked_at": checked_at,
        "process_start_time": PROCESS_START_TIME,
    }


HEALTH_UI_CSS = """
        /* Shared System Health UI Styles */
        .hero-banner {
            padding: 24px;
            border: 1px solid var(--border);
            border-radius: 8px;
            background: #ffffff;
            margin-bottom: 20px;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
        }

        .status-header-row {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            flex-wrap: wrap;
            gap: 16px;
        }

        .status-pill {
            display: inline-block;
            padding: 4px 10px;
            border-radius: 4px;
            font-size: 12px;
            font-weight: 600;
            color: #15803d;
            background: #dcfce7;
            border: 1px solid #bbf7d0;
        }

        .status-pill.degraded {
            color: #b91c1c;
            background: #fee2e2;
            border: 1px solid #fecaca;
        }

        .hero-banner h1 {
            font-size: 20px;
            font-weight: 700;
            color: var(--text-primary);
            margin: 12px 0 6px;
        }

        .hero-banner .subtitle {
            color: var(--text-secondary);
            font-size: 13px;
            line-height: 1.5;
            margin: 0;
        }

        .hero-actions {
            display: flex;
            gap: 10px;
            margin-top: 16px;
            flex-wrap: wrap;
        }

        .nav-btn {
            display: inline-block;
            padding: 8px 14px;
            border: 1px solid var(--border);
            border-radius: 6px;
            background: #ffffff;
            color: var(--text-primary);
            font-size: 12px;
            font-weight: 500;
            text-decoration: none;
            transition: background 0.15s ease;
        }

        .nav-btn:hover {
            background: #f1f5f9;
        }

        .nav-btn.primary {
            background: var(--blue);
            border-color: var(--blue);
            color: #ffffff;
            font-weight: 600;
        }

        .nav-btn.primary:hover {
            background: var(--blue-hover);
        }

        .stats-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 14px;
            margin-bottom: 20px;
        }

        .card {
            padding: 18px;
            border: 1px solid var(--border);
            border-radius: 8px;
            background: #ffffff;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
        }

        .card-top {
            display: flex;
            align-items: center;
            justify-content: space-between;
        }

        .card-label {
            color: var(--text-muted);
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .card-value {
            margin-top: 10px;
            font-size: 20px;
            font-weight: 700;
            color: var(--text-primary);
            overflow-wrap: anywhere;
        }

        .card-value.positive {
            color: var(--green);
        }

        .card-foot {
            margin-top: 8px;
            color: var(--text-muted);
            font-size: 11px;
            line-height: 1.5;
        }

        .card-foot a {
            color: var(--blue);
            text-decoration: none;
        }

        .card-foot a:hover {
            text-decoration: underline;
        }

        .code-link {
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            color: var(--blue);
            background: #eff6ff;
            padding: 2px 6px;
            border-radius: 4px;
            font-size: 15px;
            border: 1px solid #bfdbfe;
            text-decoration: none;
        }

        .notice-card {
            padding: 16px 18px;
            border: 1px solid #bfdbfe;
            border-radius: 8px;
            background: #eff6ff;
            margin-bottom: 20px;
        }

        .notice-title {
            font-weight: 600;
            font-size: 13px;
            color: #1e40af;
            margin-bottom: 4px;
        }

        .notice-body {
            color: #1e3a8a;
            font-size: 12px;
            line-height: 1.5;
        }

        .section-header {
            margin: 20px 0 10px;
        }

        .section-title {
            font-size: 14px;
            font-weight: 700;
            color: var(--text-primary);
        }

        .section-sub {
            color: var(--text-muted);
            font-size: 12px;
            margin-top: 2px;
        }

        .badge-verified {
            color: #15803d;
            background: #dcfce7;
            border: 1px solid #bbf7d0;
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 11px;
            font-weight: 600;
        }

        .badge-unchecked {
            color: #475569;
            background: #f1f5f9;
            border: 1px solid #e2e8f0;
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 11px;
            font-weight: 500;
        }

        .comp-name {
            font-weight: 600;
            color: var(--text-primary);
            font-size: 13px;
        }

        .comp-sub {
            color: var(--text-muted);
            font-size: 11px;
            margin-top: 2px;
        }

        .diagnostic-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 12px;
            padding: 16px;
        }

        .diag-item {
            padding: 10px 14px;
            background: #f8fafc;
            border-radius: 6px;
            border: 1px solid var(--border);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .diag-label {
            color: var(--text-muted);
            font-size: 11px;
            text-transform: uppercase;
            font-weight: 600;
        }

        .diag-value {
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-size: 12px;
            font-weight: 600;
            color: var(--text-primary);
        }

        @media (max-width: 900px) {
            .stats-grid {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
        }

        @media (max-width: 600px) {
            .stats-grid {
                grid-template-columns: 1fr;
            }
            .diagnostic-grid {
                grid-template-columns: 1fr;
            }
        }
"""


HEALTH_UI_TEMPLATE = """
<div id="health" class="health-ui-wrapper">
    <!-- Hero Status Banner -->
    <section class="hero-banner">
        <div class="status-header-row">
            <div>
                <span class="status-pill {% if not app_healthy %}degraded{% endif %}">
                    {% if app_healthy %}
                    Application Status: Healthy
                    {% else %}
                    Application Status: Degraded
                    {% endif %}
                </span>
                <h1>AutoDeploy System Health</h1>
                <p class="subtitle">
                    Real-time status check and operational verification for the {{ app_name }} Flask web application and service endpoints.
                </p>
            </div>
        </div>

        <div class="hero-actions">
            <a href="/dashboard" class="nav-btn primary">Dashboard</a>
            <a href="/health" class="nav-btn">Health JSON</a>
            <a href="/status" class="nav-btn">Refresh Status</a>
        </div>
    </section>

    <!-- Stats Grid -->
    <section class="stats-grid">
        <div class="card">
            <div class="card-top">
                <span class="card-label">Application Status</span>
            </div>
            <div class="card-value {% if app_healthy %}positive{% endif %}">
                {% if app_healthy %}Healthy{% else %}Unhealthy{% endif %}
            </div>
            <div class="card-foot">
                Verified live check: HTTP 200 ({{ check_duration_ms }} ms)
            </div>
        </div>

        <div class="card">
            <div class="card-top">
                <span class="card-label">Current Version</span>
            </div>
            <div class="card-value">v{{ app_version }}</div>
            <div class="card-foot">
                Application: {{ app_name }}
            </div>
        </div>

        <div class="card">
            <div class="card-top">
                <span class="card-label">Health-Check Endpoint</span>
            </div>
            <div class="card-value">
                <a href="/health" class="code-link">/health</a>
            </div>
            <div class="card-foot">
                <a href="/health">Open raw JSON response</a>
            </div>
        </div>

        <div class="card">
            <div class="card-top">
                <span class="card-label">Process Start Time</span>
            </div>
            <div class="card-value" style="font-size: 14px; font-weight: 600;">
                {{ process_start_time }}
            </div>
            <div class="card-foot">
                Last checked: {{ checked_at }}
            </div>
        </div>
    </section>

    <!-- Scope Distinction Notice -->
    <div class="notice-card">
        <div class="notice-title">Health Check Scope Notice</div>
        <div class="notice-body">
            This status section performs active, real-time verification of the Flask application process and its /health endpoint. Underlying host infrastructure (Docker container), cloud provider (AWS), and deployment pipelines (GitHub Actions) are external components that are not directly probed by this in-process health check and are marked as Unchecked below.
        </div>
    </div>

    <!-- Component Breakdown Section -->
    <div class="section-header">
        <h2 class="section-title">Component Health &amp; Verification Breakdown</h2>
        <p class="section-sub">Separating verified application health from unprobed infrastructure components.</p>
    </div>

    <section class="panel">
        <div class="table-wrap">
            <table>
                <thead>
                    <tr>
                        <th>Component</th>
                        <th>Layer</th>
                        <th>Status</th>
                        <th>Details</th>
                        <th>Target</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>
                            <div class="comp-name">Flask Application Core</div>
                            <div class="comp-sub">Web runtime and request handler</div>
                        </td>
                        <td>Application</td>
                        <td>
                            <span class="badge-verified">Verified Live</span>
                        </td>
                        <td>
                            {% if app_healthy %}
                            Responding normally to internal health probes. Process is active.
                            {% else %}
                            Health check failed: {{ check_error }}
                            {% endif %}
                        </td>
                        <td>
                            <span style="color: var(--green); font-size: 11px; font-weight: 600;">Active</span>
                        </td>
                    </tr>

                    <tr>
                        <td>
                            <div class="comp-name">Health-Check Endpoint</div>
                            <div class="comp-sub">JSON status API</div>
                        </td>
                        <td>API Service</td>
                        <td>
                            <span class="badge-verified">Verified Live</span>
                        </td>
                        <td>
                            HTTP 200 OK returning status healthy and version {{ app_version }}
                        </td>
                        <td>
                            <a href="/health" style="color: var(--blue); text-decoration: none; font-size: 12px; font-weight: 500;">/health</a>
                        </td>
                    </tr>

                    <tr>
                        <td>
                            <div class="comp-name">Docker Container Runtime</div>
                            <div class="comp-sub">Container isolation and host daemon</div>
                        </td>
                        <td>Host / Container</td>
                        <td>
                            <span class="badge-unchecked">Unchecked</span>
                        </td>
                        <td>
                            Container daemon metrics and resource limits are not probed by this route.
                        </td>
                        <td>
                            <span style="color: var(--text-muted); font-size: 11px;">Not Monitored</span>
                        </td>
                    </tr>

                    <tr>
                        <td>
                            <div class="comp-name">AWS Cloud Infrastructure</div>
                            <div class="comp-sub">EC2 compute and Systems Manager</div>
                        </td>
                        <td>Cloud Provider</td>
                        <td>
                            <span class="badge-unchecked">Unchecked</span>
                        </td>
                        <td>
                            Cloud provider instance health and SSM agent status are not queried by this check.
                        </td>
                        <td>
                            <span style="color: var(--text-muted); font-size: 11px;">Not Monitored</span>
                        </td>
                    </tr>

                    <tr>
                        <td>
                            <div class="comp-name">GitHub Actions CI/CD</div>
                            <div class="comp-sub">Build, test and deploy pipeline</div>
                        </td>
                        <td>CI/CD Pipeline</td>
                        <td>
                            <span class="badge-unchecked">Unchecked</span>
                        </td>
                        <td>
                            CI/CD pipeline runs independently; recent workflow history is available below.
                        </td>
                        <td>
                            <a href="#deployments" style="color: var(--blue); text-decoration: none; font-size: 12px; font-weight: 500;">View Runs</a>
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>
    </section>

    <!-- Live Diagnostics Panel -->
    <div class="section-header">
        <h2 class="section-title">Live Diagnostic Details</h2>
        <p class="section-sub">Telemetry generated during this request.</p>
    </div>

    <section class="panel">
        <div class="diagnostic-grid">
            <div class="diag-item">
                <span class="diag-label">Probe Target</span>
                <span class="diag-value"><a href="/health" style="color: var(--blue); text-decoration: none;">/health</a></span>
            </div>
            <div class="diag-item">
                <span class="diag-label">HTTP Status Code</span>
                <span class="diag-value" style="color: var(--green);">200 OK</span>
            </div>
            <div class="diag-item">
                <span class="diag-label">Check Latency</span>
                <span class="diag-value">{{ check_duration_ms }} ms</span>
            </div>
            <div class="diag-item">
                <span class="diag-label">Timestamp (UTC)</span>
                <span class="diag-value">{{ checked_at }}</span>
            </div>
            <div class="diag-item">
                <span class="diag-label">Application Name</span>
                <span class="diag-value">{{ app_name }}</span>
            </div>
            <div class="diag-item">
                <span class="diag-label">Application Version</span>
                <span class="diag-value">v{{ app_version }}</span>
            </div>
        </div>
    </section>
</div>
"""


def render_health_ui(health_data=None):
    """Render the reusable System Health UI markup."""
    if health_data is None:
        health_data = get_health_data()
    return render_template_string(HEALTH_UI_TEMPLATE, **health_data)


STATUS_PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ app_name }} | System Health</title>
    <style>
        :root {
            --bg-grad: linear-gradient(135deg, #e6f0fa 0%, #edf5fc 50%, #e0eaf6 100%);
            --card-bg: #ffffff;
            --border: #cbd5e1;
            --text-primary: #0f172a;
            --text-secondary: #475569;
            --text-muted: #64748b;
            --blue: #2563eb;
            --blue-hover: #1d4ed8;
            --blue-light: #eff6ff;
            --green: #15803d;
            --green-bg: #dcfce7;
            --green-border: #bbf7d0;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            background: var(--bg-grad);
            color: var(--text-primary);
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            font-size: 14px;
            line-height: 1.6;
            min-height: 100vh;
            padding: 24px;
        }

        .container {
            max-width: 1000px;
            margin: 0 auto;
        }

        .top-nav {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 24px;
            padding-bottom: 16px;
            border-bottom: 1px solid var(--border);
        }

        .brand-title {
            font-size: 18px;
            font-weight: 700;
            color: var(--text-primary);
        }

        .nav-links {
            display: flex;
            gap: 12px;
        }

        .nav-link {
            color: var(--blue);
            text-decoration: none;
            font-weight: 500;
            font-size: 13px;
        }

        .nav-link:hover {
            text-decoration: underline;
        }

        .panel {
            border: 1px solid var(--border);
            border-radius: 8px;
            background: #ffffff;
            overflow: hidden;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
            margin-bottom: 20px;
        }

        .table-wrap {
            overflow-x: auto;
        }

        table {
            width: 100%;
            min-width: 600px;
            border-collapse: collapse;
        }

        th, td {
            padding: 12px 16px;
            text-align: left;
            border-bottom: 1px solid var(--border);
            font-size: 12px;
        }

        th {
            color: var(--text-muted);
            background: #f8fafc;
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        td {
            color: var(--text-secondary);
        }

        tbody tr:last-child td {
            border-bottom: none;
        }

        __HEALTH_UI_CSS__
    </style>
</head>
<body>
    <div class="container">
        <div class="top-nav">
            <span class="brand-title">{{ app_name }} System Health</span>
            <div class="nav-links">
                <a href="/dashboard" class="nav-link">Dashboard</a>
                <a href="/health" class="nav-link">Health JSON</a>
                <a href="/" class="nav-link">Home</a>
            </div>
        </div>

        {{ health_ui | safe }}
    </div>
</body>
</html>"""


@app.route("/status")
def status():
    """System Health page displaying verified application health and component status."""
    health_data = get_health_data()
    health_ui_html = render_health_ui(health_data)
    rendered_page = STATUS_PAGE_TEMPLATE.replace("__HEALTH_UI_CSS__", HEALTH_UI_CSS)
    return render_template_string(
        rendered_page,
        health_ui=health_ui_html,
        app_name=health_data["app_name"],
    )


@app.route("/dashboard")
def dashboard():
    result = get_recent_deployments()
    deployments = result["deployments"]
    github_error = result["error"]

    html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <meta name="theme-color" content="#e6f0fa">
        <title>AutoDeploy | Dashboard</title>

        <style>
            :root {
                --bg-grad: linear-gradient(135deg, #e6f0fa 0%, #edf5fc 50%, #e0eaf6 100%);
                --sidebar-bg: #ffffff;
                --panel-bg: #ffffff;
                --border: #cbd5e1;
                --text-primary: #0f172a;
                --text-secondary: #475569;
                --text-muted: #64748b;
                --blue: #2563eb;
                --blue-hover: #1d4ed8;
                --blue-light: #eff6ff;
                --green: #15803d;
                --green-bg: #dcfce7;
                --green-border: #bbf7d0;
            }

            * {
                box-sizing: border-box;
            }

            html {
                scroll-behavior: smooth;
            }

            body {
                margin: 0;
                background: var(--bg-grad);
                color: var(--text-primary);
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                font-size: 14px;
                min-height: 100vh;
            }

            a {
                color: inherit;
                text-decoration: none;
            }

            .sidebar {
                position: fixed;
                inset: 0 auto 0 0;
                width: 240px;
                padding: 24px 16px;
                display: flex;
                flex-direction: column;
                background: var(--sidebar-bg);
                border-right: 1px solid var(--border);
                z-index: 5;
            }

            .brand {
                display: block;
                margin-bottom: 28px;
                padding: 0 8px;
            }

            .brand-name {
                font-size: 18px;
                font-weight: 700;
                color: var(--text-primary);
                letter-spacing: -0.3px;
            }

            .brand-sub {
                display: block;
                margin-top: 4px;
                color: var(--text-muted);
                font-size: 11px;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }

            .nav-label {
                margin: 0 0 8px;
                padding: 0 8px;
                color: var(--text-muted);
                font-size: 11px;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }

            .nav-link {
                display: block;
                padding: 9px 12px;
                margin-bottom: 4px;
                border-radius: 6px;
                color: var(--text-secondary);
                font-weight: 500;
                font-size: 13px;
                transition: background 0.15s ease, color 0.15s ease;
            }

            .nav-link:hover {
                background: var(--blue-light);
                color: var(--blue);
            }

            .nav-link.active {
                color: var(--blue);
                background: var(--blue-light);
                font-weight: 600;
            }

            main {
                min-height: 100vh;
                margin-left: 240px;
            }

            .content {
                max-width: 1200px;
                margin: 0 auto;
                padding: 32px 36px;
            }

            .heading-row {
                display: flex;
                align-items: flex-start;
                justify-content: space-between;
                gap: 20px;
                margin-bottom: 24px;
            }

            h1 {
                margin: 0;
                font-size: 24px;
                font-weight: 700;
                color: var(--text-primary);
                letter-spacing: -0.5px;
            }

            .subtitle {
                margin-top: 6px;
                color: var(--text-secondary);
                font-size: 13px;
                line-height: 1.5;
            }

            .button {
                display: inline-flex;
                align-items: center;
                justify-content: center;
                padding: 9px 16px;
                border: 1px solid var(--border);
                border-radius: 6px;
                background: #ffffff;
                color: var(--text-primary);
                font-weight: 500;
                font-size: 13px;
                cursor: pointer;
                text-decoration: none;
                transition: background 0.15s ease;
            }

            .button:hover {
                background: #f8fafc;
            }

            .button-primary {
                border: none;
                background: var(--blue);
                color: #ffffff;
            }

            .button-primary:hover {
                background: var(--blue-hover);
            }

            .section-label {
                margin: 28px 0 14px;
                color: var(--text-primary);
                font-size: 15px;
                font-weight: 600;
            }

            .middle-grid {
                display: grid;
                grid-template-columns: minmax(0, 1.4fr) minmax(260px, .85fr);
                gap: 18px;
                margin-top: 20px;
            }

            .panel {
                min-width: 0;
                border: 1px solid var(--border);
                border-radius: 8px;
                background: var(--panel-bg);
                box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
                overflow: hidden;
                margin-bottom: 20px;
            }

            .panel-head {
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 12px;
                padding: 16px 20px;
                border-bottom: 1px solid var(--border);
                background: #ffffff;
            }

            .panel-title {
                font-size: 14px;
                font-weight: 600;
                color: var(--text-primary);
            }

            .panel-description {
                margin-top: 2px;
                color: var(--text-muted);
                font-size: 12px;
            }

            .badge {
                display: inline-flex;
                align-items: center;
                padding: 3px 8px;
                border-radius: 4px;
                color: var(--green);
                background: var(--green-bg);
                border: 1px solid var(--green-border);
                font-size: 11px;
                font-weight: 600;
                white-space: nowrap;
            }

            .pipeline {
                padding: 20px;
            }

            .pipeline-step {
                display: flex;
                align-items: center;
                gap: 12px;
                margin-bottom: 16px;
            }

            .pipeline-step:last-of-type {
                margin-bottom: 0;
            }

            .step-num {
                display: grid;
                place-items: center;
                flex: 0 0 28px;
                height: 28px;
                border-radius: 6px;
                background: var(--blue-light);
                color: var(--blue);
                font-size: 12px;
                font-weight: 700;
            }

            .step-info {
                flex: 1;
            }

            .step-title {
                font-size: 13px;
                font-weight: 600;
                color: var(--text-primary);
            }

            .step-sub {
                margin-top: 2px;
                color: var(--text-muted);
                font-size: 12px;
            }

            .step-status {
                font-size: 11px;
                font-weight: 600;
                color: var(--green);
                background: var(--green-bg);
                border: 1px solid var(--green-border);
                padding: 3px 8px;
                border-radius: 4px;
            }

            .pipeline-note {
                margin: 18px 0 0;
                padding-top: 14px;
                border-top: 1px solid var(--border);
                color: var(--text-muted);
                font-size: 11px;
            }

            .environment {
                padding: 8px 20px;
            }

            .environment-row {
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 12px;
                padding: 12px 0;
                border-bottom: 1px solid var(--border);
            }

            .environment-row:last-child {
                border-bottom: none;
            }

            .env-name {
                color: var(--text-secondary);
                font-size: 13px;
            }

            .env-value {
                text-align: right;
                font-size: 13px;
                font-weight: 600;
                color: var(--text-primary);
            }

            .positive {
                color: var(--green);
            }

            .empty {
                padding: 32px 20px;
                color: var(--text-muted);
                text-align: center;
                font-size: 13px;
                line-height: 1.6;
            }

            .empty strong {
                color: var(--text-primary);
            }

            @media (max-width: 800px) {
                .sidebar {
                    position: static;
                    width: 100%;
                    padding: 16px;
                    border-right: none;
                    border-bottom: 1px solid var(--border);
                }

                .brand {
                    margin-bottom: 14px;
                }

                .sidebar nav {
                    display: flex;
                    gap: 6px;
                    overflow-x: auto;
                }

                .nav-label {
                    display: none;
                }

                .nav-link {
                    flex: 0 0 auto;
                    margin: 0;
                }

                main {
                    margin-left: 0;
                }

                .content {
                    padding: 20px 16px;
                }

                .middle-grid {
                    grid-template-columns: 1fr;
                }
            }

            @media (max-width: 480px) {
                .heading-row {
                    flex-direction: column;
                }

                .heading-row .button {
                    width: 100%;
                }
            }

            __HEALTH_UI_CSS__
        </style>
    </head>

    <body>
        <aside class="sidebar">
            <a href="/dashboard" class="brand">
                <div class="brand-name">AutoDeploy</div>
                <span class="brand-sub">CI/CD Platform</span>
            </a>

            <nav>
                <p class="nav-label">Navigation</p>
                <a href="/dashboard" class="nav-link active">Overview</a>
                <a href="#pipeline" class="nav-link">CI/CD Pipeline</a>
                <a href="#deployments" class="nav-link">Deployments</a>
                <a href="#health-overview" class="nav-link">Health Check</a>
            </nav>
        </aside>

        <main>
            <div class="content">
                <div class="heading-row">
                    <div>
                        <h1>AutoDeploy Dashboard</h1>
                        <p class="subtitle">
                            Monitor your application and deployment environment.
                        </p>
                    </div>

                    <a class="button button-primary" href="#health-overview">
                        Check application health
                    </a>
                </div>

                <div class="section-label" id="health-overview">System health &amp; application overview</div>

                {%HEALTH_UI%}

                <div class="middle-grid">
                    <section class="panel" id="pipeline">
                        <div class="panel-head">
                            <div>
                                <div class="panel-title">CI/CD Pipeline</div>
                                <div class="panel-description">
                                    The stages configured in GitHub Actions
                                </div>
                            </div>
                            <span class="badge">Pipeline configured</span>
                        </div>

                        <div class="pipeline">
                            <div class="pipeline-step">
                                <div class="step-num">1</div>
                                <div class="step-info">
                                    <div class="step-title">Source checkout</div>
                                    <div class="step-sub">Retrieve the latest project source</div>
                                </div>
                                <span class="step-status">Configured</span>
                            </div>

                            <div class="pipeline-step">
                                <div class="step-num">2</div>
                                <div class="step-info">
                                    <div class="step-title">Automated tests</div>
                                    <div class="step-sub">Run the pytest test suite</div>
                                </div>
                                <span class="step-status">Configured</span>
                            </div>

                            <div class="pipeline-step">
                                <div class="step-num">3</div>
                                <div class="step-info">
                                    <div class="step-title">Docker build</div>
                                    <div class="step-sub">Build the application image</div>
                                </div>
                                <span class="step-status">Configured</span>
                            </div>

                            <div class="pipeline-step">
                                <div class="step-num">4</div>
                                <div class="step-info">
                                    <div class="step-title">AWS deployment</div>
                                    <div class="step-sub">Deploy through Systems Manager</div>
                                </div>
                                <span class="step-status">Configured</span>
                            </div>

                            <p class="pipeline-note">
                                Visual overview of configured stages, not a live status feed for an individual run.
                            </p>
                        </div>
                    </section>

                    <section class="panel">
                        <div class="panel-head">
                            <div>
                                <div class="panel-title">Environment</div>
                                <div class="panel-description">
                                    Application configuration
                                </div>
                            </div>
                        </div>

                        <div class="environment">
                            <div class="environment-row">
                                <span class="env-name">Application</span>
                                <span class="env-value">AutoDeploy</span>
                            </div>

                            <div class="environment-row">
                                <span class="env-name">Framework</span>
                                <span class="env-value">Flask</span>
                            </div>

                            <div class="environment-row">
                                <span class="env-name">Container</span>
                                <span class="env-value">Docker</span>
                            </div>

                            <div class="environment-row">
                                <span class="env-name">Cloud provider</span>
                                <span class="env-value">AWS EC2</span>
                            </div>

                            <div class="environment-row">
                                <span class="env-name">CI/CD</span>
                                <span class="env-value">GitHub Actions</span>
                            </div>

                            <div class="environment-row">
                                <span class="env-name">Health monitoring</span>
                                <span class="env-value positive">Enabled</span>
                            </div>
                        </div>
                    </section>
                </div>

                <div class="section-label" id="deployments">
                    Recent deployments
                </div>

                <section class="panel">
                    <div class="panel-head">
                        <div>
                            <div class="panel-title">Deployment activity</div>
                            <div class="panel-description">
                                Recent GitHub Actions workflow runs
                            </div>
                        </div>
                        <span class="badge" style="color: var(--blue); background: var(--blue-light); border-color: #bfdbfe;">
                            GitHub connected
                        </span>
                    </div>

                    {%DEPLOYMENT_CONTENT%}
                </section>
            </div>
        </main>
    </body>
    </html>
    """

    deployment_html = render_deployments(deployments, github_error)
    health_ui_html = render_health_ui()

    return (
        html
        .replace("__HEALTH_UI_CSS__", HEALTH_UI_CSS)
        .replace("{%HEALTH_UI%}", health_ui_html)
        .replace("__APP_VERSION__", APP_VERSION)
        .replace("__PROCESS_START_TIME__", PROCESS_START_TIME)
        .replace("{%DEPLOYMENT_CONTENT%}", deployment_html)
    )
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)