# FASTAPI BLOG
# VPS DEPLOYMENT & SERVER HARDENING

**Project:** FastAPI Blog  
**Deployment milestone:** Video 18 — VPS Deployment  
**Platform:** AWS EC2  
**Operating System:** Ubuntu 26.04.1 LTS  
**Application Stack:** FastAPI, Uvicorn, PostgreSQL, Nginx  
**Domain:** https://blawg.duckdns.org  
**GitHub Repository:** https://github.com/HackerX-47/learning-FastAPI  
**Deployment Branch:** `video_18`

---

## Table of Contents

- [1. PROJECT OVERVIEW](#1-project-overview)
  - [1.1 Objective](#11-objective)
  - [1.2 Technology Stack](#12-technology-stack)
- [2. SERVER INFRASTRUCTURE](#2-server-infrastructure)
  - [2.1 AWS EC2 Configuration](#21-aws-ec2-configuration)
  - [2.2 Linux User Management](#22-linux-user-management)
  - [2.3 Application Directory Structure](#23-application-directory-structure)
- [3. APPLICATION DEPLOYMENT](#3-application-deployment)
  - [3.1 Dependency Management](#31-dependency-management)
  - [3.2 Uvicorn Configuration](#32-uvicorn-configuration)
- [4. SYSTEMD SERVICE CONFIGURATION](#4-systemd-service-configuration)
  - [4.1 Why systemd?](#41-why-systemd)
  - [4.2 Service Configuration](#42-service-configuration)
  - [4.3 Managing the Service](#43-managing-the-service)
- [5. NGINX CONFIGURATION](#5-nginx-configuration)
  - [5.1 Why Nginx?](#51-why-nginx)
  - [5.2 Nginx Configuration Files](#52-nginx-configuration-files)
  - [5.3 Request Flow](#53-request-flow)
  - [5.4 Reverse Proxy](#54-reverse-proxy)
  - [5.5 Static File Serving](#55-static-file-serving)
  - [5.6 Nginx Security Headers](#56-nginx-security-headers)
  - [5.7 HTTP Strict Transport Security (HSTS)](#57-http-strict-transport-security-hsts)
  - [5.8 Upload Size Restriction](#58-upload-size-restriction)
  - [5.9 Directory Listing](#59-directory-listing)
  - [5.10 Validating Nginx](#510-validating-nginx)
- [6. DOMAIN AND HTTPS CONFIGURATION](#6-domain-and-https-configuration)
  - [6.1 DuckDNS](#61-duckdns)
  - [6.2 HTTPS with Certbot](#62-https-with-certbot)
  - [6.3 Certificate Renewal Verification](#63-certificate-renewal-verification)
- [7. POSTGRESQL DATABASE](#7-postgresql-database)
  - [7.1 Production Database](#71-production-database)
  - [7.2 Alembic Migrations](#72-alembic-migrations)
  - [7.3 Database Availability](#73-database-availability)
- [8. AWS S3 INTEGRATION](#8-aws-s3-integration)
  - [8.1 Purpose](#81-purpose)
  - [8.2 IAM Role](#82-iam-role)
  - [8.3 Security Considerations](#83-security-considerations)
- [9. SERVER HARDENING](#9-server-hardening)
- [10. IMPORTANT DEPLOYMENT ISSUES AND RESOLUTIONS](#10-important-deployment-issues-and-resolutions)
- [11. FINAL DEPLOYMENT VERIFICATION](#11-final-deployment-verification)
- [12. FUTURE IMPROVEMENTS](#12-future-improvements)
  - [12.1 Dockerization](#121-dockerization)
  - [12.2 Automated PostgreSQL Backups](#122-automated-postgresql-backups)
  - [12.3 Monitoring and Observability](#123-monitoring-and-observability)
  - [12.4 Deployment Automation](#124-deployment-automation)
- [13. SECURITY AND OPERATIONAL LESSONS](#13-security-and-operational-lessons)
- [14. FINAL DEPLOYMENT SUMMARY](#14-final-deployment-summary)

---

# 1. PROJECT OVERVIEW

## 1.1 Objective

The objective of this deployment was to move the FastAPI Blog application from a local development environment to a publicly accessible production server.

The deployment involved:

- Provisioning and configuring an AWS EC2 instance.
- Setting up a dedicated Linux application user.
- Deploying the FastAPI application.
- Configuring PostgreSQL as the production database.
- Configuring Uvicorn as the ASGI application server.
- Setting up Nginx as a reverse proxy.
- Connecting a custom DuckDNS domain.
- Enabling HTTPS using Let's Encrypt and Certbot.
- Configuring AWS S3 for profile image storage.
- Implementing server security and hardening measures.
- Configuring application and system services to run persistently.

The final application became publicly accessible through:

**https://blawg.duckdns.org**

## 1.2 Technology Stack

| Component | Technology |
|---|---|
| Cloud Provider | AWS |
| Compute | Amazon EC2 |
| Instance Type | t3.small |
| Operating System | Ubuntu 26.04.1 LTS |
| Backend Framework | FastAPI |
| ASGI Server | Uvicorn |
| Reverse Proxy | Nginx |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| Dependency Management | uv |
| Object Storage | Amazon S3 |
| Domain | DuckDNS |
| SSL/TLS | Let's Encrypt |
| Certificate Management | Certbot |
| Process Management | systemd |
| Firewall | UFW |
| Intrusion Prevention | Fail2Ban |
| Automatic Security Updates | Unattended Upgrades |
| Version Control | Git and GitHub |

---

# 2. SERVER INFRASTRUCTURE

```text
 Internet / User browser - - DNS lookup - -> DuckDNS (blawg.duckdns.org)
            |
            | HTTPS :443
            v
+-- AWS EC2 | ap-south-1 | t3.small | Ubuntu 26.04.1 +
|                                                    |
|   Nginx  (reverse proxy, TLS, serves /static/)     |
|           |                                        |
|           | 127.0.0.1:8000                         |
|           v                                        |
|   Uvicorn                                          |
|           |                                        |
|           | ASGI                                   |
|           v                                        |
|   FastAPI  (user: hckrx) --------------------------|--- IAM role ---> Amazon S3
|           |                                        |                  (back-in-black, us-east-1)
|           | SQLAlchemy                             |
|           v                                        |
|   PostgreSQL  (blog_db)                            |
|                                                    |
+----------------------------------------------------+
```

*DuckDNS only resolves the domain name; web traffic does not pass through it.*

## 2.1 AWS EC2 Configuration

The application was deployed on an AWS EC2 virtual machine.

| Configuration | Value |
|---|---|
| Cloud Provider | AWS |
| AWS Region | Mumbai |
| Region Code | ap-south-1 |
| Instance Type | t3.small |
| Operating System | Ubuntu 26.04.1 LTS |
| Hostname | snow |
| Public IP recorded | 52.66.252.115 |
| Private IP recorded | 172.31.5.67 |
| Application Domain | blawg.duckdns.org |

> [!CAUTION]
> **Historical snapshot**
>
> Note: The recorded public IP is a deployment snapshot. It may change if an Elastic IP is not associated with the instance.

## 2.2 Linux User Management

Two Linux users were used to separate administrative responsibilities from application execution.

### ubuntu

The administrative account.

Responsibilities:
- Installing system packages.
- Managing Nginx.
- Configuring systemd.
- Managing firewall rules.
- Configuring SSH.
- Managing system-level services.
- Performing administrative operations using sudo.

### hckrx

The dedicated application account.

Responsibilities:
- Owning the FastAPI project.
- Running the Uvicorn application.
- Managing application-level files.
- Running application-related commands.

> [!IMPORTANT]
> **Least privilege**
>
> The account does not have sudo privileges.
>
> This separation follows the principle of least privilege: the application should not run with unnecessary administrative permissions.

## 2.3 Application Directory Structure

The production application is located at:

`/opt/fastapi-blog`

Important paths:

```text
/opt/fastapi-blog/
    ├── .venv/
    ├── static/
    ├── templates/
    ├── main.py
    ├── routers/
    ├── models.py
    ├── database.py
    ├── config.py
    ├── alembic/
    ├── alembic.ini
    ├── pyproject.toml
    └── uv.lock
```

The exact directory contents may evolve as the project develops.

The virtual environment is located at:

`/opt/fastapi-blog/.venv`

The application runs under the `hckrx` user.

---

# 3. APPLICATION DEPLOYMENT

## 3.1 Dependency Management

The project uses `uv` for Python dependency management.

The deployment environment uses the project's dependency configuration and lockfile.

Typical dependency synchronization command:

```bash
uv sync
```

Using the lockfile helps maintain consistent dependency versions between development and deployment environments.

## 3.2 Uvicorn Configuration

Uvicorn is used as the ASGI server for the FastAPI application.

The application listens on:

```text
127.0.0.1:8000
```

> [!IMPORTANT]
> **Loopback binding**
>
> It is intentionally bound to the loopback interface instead of being exposed directly to the public internet.
>
> Nginx handles external traffic and forwards application requests to Uvicorn.

The configured startup command is:

```bash
/opt/fastapi-blog/.venv/bin/uvicorn main:app \
    --host 127.0.0.1 \
    --port 8000 \
    --proxy-headers \
    --forwarded-allow-ips=127.0.0.1
```

### Why proxy headers are required

When Nginx acts as a reverse proxy, the application may otherwise see the proxy's IP address rather than the original client's IP address.

Proxy headers allow the application to interpret forwarded information such as the original client address and request scheme.

The trusted proxy list is restricted to:

`127.0.0.1`

This prevents arbitrary external clients from being trusted to supply forwarded headers.

---

# 4. SYSTEMD SERVICE CONFIGURATION

## 4.1 Why systemd?

Running Uvicorn manually inside a terminal is unsuitable for production.

The process could stop when the terminal closes, and it would not automatically restart after a server reboot.

systemd solves these problems by managing the application as a persistent Linux service.

## 4.2 Service Configuration

Service file:

`/etc/systemd/system/fastapi-blog.service`

Configuration:

```ini
[Unit]
Description=FastAPI Blog Application
After=network.target postgresql.service

[Service]
User=hckrx
Group=hckrx
WorkingDirectory=/opt/fastapi-blog

ExecStart=/opt/fastapi-blog/.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000 --proxy-headers --forwarded-allow-ips=127.0.0.1

Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### Important directives

- `User=hckrx`: Runs the application using the dedicated application account.
- `Group=hckrx`: Sets the process group.
- `WorkingDirectory`: Defines the application directory.
- `ExecStart`: Starts Uvicorn.
- `Restart=always`: Automatically restarts the process if it exits.
- `RestartSec=5`: Waits five seconds before restarting.
- `WantedBy=multi-user.target`: Enables the service during normal system startup.

## 4.3 Managing the Service

After modifying the service configuration:

```bash
sudo systemctl daemon-reload
```

Restart the application:

```bash
sudo systemctl restart fastapi-blog
```

Check status:

```bash
sudo systemctl status fastapi-blog
```

Check whether it is active:

```bash
sudo systemctl is-active fastapi-blog
```

View recent application logs:

```bash
sudo journalctl -u fastapi-blog -n 50 --no-pager
```

Follow logs in real time:

```bash
sudo journalctl -u fastapi-blog -f
```

---

# 5. NGINX CONFIGURATION

## 5.1 Why Nginx?

Nginx acts as the public-facing reverse proxy.

Instead of exposing Uvicorn directly, all incoming HTTP and HTTPS traffic reaches Nginx first.

Nginx then forwards application requests to Uvicorn running locally.

Benefits include:

- Reverse proxy functionality.
- HTTPS termination.
- Static file serving.
- Request size restrictions.
- Security headers.
- Centralized handling of incoming traffic.

## 5.2 Nginx Configuration Files

The active site configuration is:

`/etc/nginx/sites-available/fastapi-blog`

Enabled through:

`/etc/nginx/sites-enabled/fastapi-blog`

## 5.3 Request Flow

```text
                 INTERNET
                     |
                     |
               USER BROWSER
                     |
                     |
              blawg.duckdns.org
                     |
                     |
                AWS EC2
                     |
                     |
                  NGINX
                 /     \
                /       \
               /         \
         Static Files   Reverse Proxy
                            |
                            |
                    127.0.0.1:8000
                            |
                            |
                         Uvicorn
                            |
                            |
                        FastAPI
                            |
                            |
                       PostgreSQL
```

## 5.4 Reverse Proxy

Nginx forwards application requests to:

```text
http://127.0.0.1:8000
```

The Uvicorn application remains inaccessible directly from the public network.

## 5.5 Static File Serving

Initially, static files were served through FastAPI's StaticFiles mount.

The application includes:

```python
from fastapi.staticfiles import StaticFiles

app.mount(
    "/static",
    StaticFiles(directory="static"),
    name="static"
)
```

However, Nginx was subsequently configured to serve static assets directly.

Configuration:

```nginx
location /static/ {
    alias /opt/fastapi-blog/static/;
    expires 7d;
    add_header Cache-Control "public";
}
```

This allows Nginx to serve CSS, JavaScript, icons and other static resources without passing every request through FastAPI.

## 5.6 Nginx Security Headers

The following headers were configured inside the HTTPS server block:

```nginx
add_header X-Frame-Options "SAMEORIGIN" always;

add_header X-Content-Type-Options "nosniff" always;

add_header Referrer-Policy "strict-origin-when-cross-origin" always;

add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;
```

### Purpose

**X-Frame-Options**

Restricts framing of the website by other origins, helping mitigate clickjacking.

**X-Content-Type-Options**

Prevents browsers from MIME-sniffing responses.

**Referrer-Policy**

Controls how much referrer information is shared with other websites.

**Permissions-Policy**

Restricts browser capabilities such as camera, microphone and geolocation.

## 5.7 HTTP Strict Transport Security (HSTS)

Initially, the HTTPS response did not contain an HSTS header.

The following directive was added:

```nginx
add_header Strict-Transport-Security "max-age=31536000" always;
```

This instructs browsers to use HTTPS for the domain for the specified duration after receiving the policy over HTTPS.

The configured duration is one year.

> [!IMPORTANT]
> **HSTS scope**
>
> `includeSubDomains` and `preload` were intentionally not added.

## 5.8 Upload Size Restriction

Nginx has a default request body limit of approximately 1 MB.

The application allows profile uploads up to 5 MiB:

```python
max_upload_size_bytes: int = 5 * 1024 * 1024
```

The application also checks uploaded content against this configured limit.

To align Nginx with the application, the HTTPS server block was configured with:

```nginx
client_max_body_size 5M;
```

This prevents Nginx from rejecting uploads before they reach FastAPI.

## 5.9 Directory Listing

The following command was used to inspect the active Nginx configuration:

```bash
sudo nginx -T | grep -n -i autoindex
```

No explicit `autoindex` directive was found.

Nginx defaults to:

```nginx
autoindex off;
```

Therefore, directory listing was not enabled.

## 5.10 Validating Nginx

Before reloading Nginx:

```bash
sudo nginx -t
```

If the configuration is valid:

```bash
sudo systemctl reload nginx
```

Inspect the active configuration:

```bash
sudo nginx -T
```

---

# 6. DOMAIN AND HTTPS CONFIGURATION

## 6.1 DuckDNS

The domain used for the application is:

`blawg.duckdns.org`

DuckDNS maps the domain to the EC2 instance's public IP address.

The domain was configured to resolve to the server's public address.

## 6.2 HTTPS with Certbot

Let's Encrypt was used to obtain an SSL/TLS certificate.

Certbot manages the certificate and its renewal process.

The certificate directory is:

```text
/etc/letsencrypt/live/blawg.duckdns.org/
```

Important certificate files include:

- `fullchain.pem`
- `privkey.pem`

The website is available over HTTPS:

https://blawg.duckdns.org

## 6.3 Certificate Renewal Verification

Automatic certificate renewal must be tested to ensure the certificate will not unexpectedly expire.

The following command was executed:

```bash
sudo certbot renew --dry-run
```

The dry run completed successfully for the domain.

This verified that the renewal process could complete successfully at the time of testing.

---

# 7. POSTGRESQL DATABASE

## 7.1 Production Database

The application uses PostgreSQL as its production database.

Recorded database configuration:

| Setting | Value |
|---|---|
| Database | blog_db |
| Database User | blog_user |
| Database Engine | PostgreSQL |

> [!WARNING]
> **Credentials**
>
> Database credentials are stored in the production environment configuration and should never be committed to GitHub.

## 7.2 Alembic Migrations

Alembic is used to manage database schema migrations.

The migration system allows changes to the SQLAlchemy models to be translated into controlled database schema updates.

Typical migration command:

```bash
uv run alembic revision --autogenerate -m "migration description"
```

Apply migrations:

```bash
uv run alembic upgrade head
```

> [!CAUTION]
> **Production migrations**
>
> Production migrations should always be reviewed before application.
>
> A migration may modify or remove existing data, so a recoverable backup should be available before risky schema changes.

## 7.3 Database Availability

PostgreSQL is managed as a system service on the deployed server.

Check status:

```bash
sudo systemctl status postgresql
```

Check whether it is active:

```bash
sudo systemctl is-active postgresql
```

---

# 8. AWS S3 INTEGRATION

## 8.1 Purpose

Amazon S3 is used for storing profile images.

This keeps uploaded image objects separate from the application server's local filesystem.

Recorded S3 configuration:

| Setting | Value |
|---|---|
| Cloud Provider | AWS |
| Service | Amazon S3 |
| Bucket | back-in-black |
| Region | us-east-1 |
| Access Method | EC2 IAM Role |

## 8.2 IAM Role

The EC2 instance uses an IAM role to access S3.

This avoids placing long-lived AWS access keys directly inside the application configuration.

The existing role has limited permissions for profile-image operations.

The exact IAM policy JSON was not captured in the deployment notes.

## 8.3 Security Considerations

> [!WARNING]
> **S3 and AWS credentials**
>
> - Do not hardcode AWS access keys.
> - Do not commit AWS credentials to GitHub.
> - Use IAM roles instead of long-lived credentials where possible.
> - Restrict permissions to the required S3 bucket and operations.
> - Avoid public access to private user-uploaded objects.
> - Consider object versioning and recovery policies.

---

# 9. SERVER HARDENING

Server hardening was performed to reduce the attack surface and improve the security and reliability of the production environment.

The following sections document the 25-task checklist.

| # | Task | Key setting / result | Status |
|---|---|---|---|
| 01 | [Verify Ubuntu Version](#task-01--verify-ubuntu-version) | Ubuntu 26.04.1 LTS | ✅ Completed |
| 02 | [Update System Packages](#task-02--update-system-packages) | apt update · apt upgrade | ✅ Completed |
| 03 | [Disable Root SSH Login](#task-03--disable-root-ssh-login) | PermitRootLogin no | ✅ Completed |
| 04 | [Disable SSH Password Authentication](#task-04--disable-ssh-password-authentication) | PasswordAuthentication no | ✅ Completed |
| 05 | [Verify SSH Key Permissions](#task-05--verify-ssh-key-permissions) | 700 · 600 | ✅ Completed |
| 06 | [Configure Timezone](#task-06--configure-timezone) | Asia/Kolkata | ✅ Completed |
| 07 | [Configure Hostname](#task-07--configure-hostname) | snow | ✅ Completed |
| 08 | [Configure Hostname Resolution](#task-08--configure-hostname-resolution) | 127.0.1.1 snow | ✅ Completed |
| 09 | [Configure UFW Firewall](#task-09--configure-ufw-firewall) | Allow 22, 80, 443 | ✅ Completed |
| 10 | [Install and Configure Fail2Ban](#task-10--install-and-configure-fail2ban) | sshd jail · maxretry 5 | ✅ Completed |
| 11 | [Enable Unattended Upgrades](#task-11--enable-unattended-upgrades) | 20auto-upgrades | ✅ Completed |
| 12 | [Configure Automatic Reboot Policy](#task-12--configure-automatic-reboot-policy) | Automatic reboot disabled | ✅ Completed |
| 13 | [Verify Certbot Renewal](#task-13--verify-certbot-renewal) | Dry run successful | ✅ Completed |
| 14 | [Configure Nginx Security Headers](#task-14--configure-nginx-security-headers) | Four headers added | ✅ Completed |
| 15 | [Enable HSTS](#task-15--enable-hsts) | max-age=31536000 | ✅ Completed |
| 16 | [Configure Nginx Static File Serving](#task-16--configure-nginx-static-file-serving) | ACLs for www-data | ✅ Completed |
| 17 | [Configure Uvicorn Proxy Headers](#task-17--configure-uvicorn-proxy-headers) | --proxy-headers | ✅ Completed |
| 18 | [Check WebSocket Usage](#task-18--check-websocket-usage) | WebSockets not used | ➖ Not applicable |
| 19 | [Configure Nginx Upload Size Limit](#task-19--configure-nginx-upload-size-limit) | client_max_body_size 5M | ✅ Completed |
| 20 | [Disable Directory Listing](#task-20--disable-directory-listing) | autoindex off (default) | ✅ Completed |
| 21 | [Check Application Logs and Health](#task-21--check-application-logs-and-health) | Services active · HTTP 200 | ✅ Completed |
| 22 | [Check Disk Usage and Remove Old Repository Clone](#task-22--check-disk-usage-and-remove-old-repository-clone) | 41% used (snapshot) | ✅ Completed |
| 23 | [Check Inode Usage](#task-23--check-inode-usage) | 14% used (snapshot) | ✅ Completed |
| 24 | [Check RAM and Configure Swap](#task-24--check-ram-and-configure-swap) | 1 GiB swap file | ✅ Completed |
| 25 | [Final Health Audit](#task-25--final-health-audit) | Four services active · HTTP 200 | ✅ Completed |

## TASK 01 — Verify Ubuntu Version

Confirmed operating system:

```text
Ubuntu 26.04.1 LTS
```

The operating system version was checked to understand the environment and available package management configuration.

## TASK 02 — Update System Packages

System packages were updated.

The purpose was to ensure the server had current package versions and security fixes.

Typical commands:

```bash
sudo apt update
sudo apt upgrade -y
```

The updates were reported as completed.

## TASK 03 — Disable Root SSH Login

Direct SSH access as root was disabled.

Configuration file:

```text
/etc/ssh/sshd_config.d/00-disable-root-login.conf
```

Configuration:

```text
PermitRootLogin no
```

Validate the SSH configuration:

```bash
sudo sshd -t
```

Verify the effective setting:

```bash
sudo sshd -T | grep permitrootlogin
```

Expected:

```text
permitrootlogin no
```

SSH was reloaded after validation.

## TASK 04 — Disable SSH Password Authentication

Password-based SSH authentication was disabled.

The existing cloud-init SSH configuration contained:

```text
PasswordAuthentication no
```

This makes SSH key-based authentication the expected access method.

## TASK 05 — Verify SSH Key Permissions

SSH-related permissions were checked.

Expected permissions:

```text
~/.ssh              700
~/.ssh/authorized_keys 600
```

The restrictive permissions help prevent unauthorized modification or access to SSH authentication files.

## TASK 06 — Configure Timezone

The server timezone was changed from UTC to:

```text
Asia/Kolkata
```

This makes system timestamps and operational logs easier to interpret in Indian Standard Time.

## TASK 07 — Configure Hostname

The server hostname was configured as:

```text
snow
```

## TASK 08 — Configure Hostname Resolution

The `/etc/hosts` file was configured with:

```text
127.0.1.1 snow
```

Verification:

```bash
getent hosts snow
```

The hostname resolved successfully.

## TASK 09 — Configure UFW Firewall

UFW was enabled.

Default policies:

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
```

Allowed ports:

```bash
sudo ufw allow 22
sudo ufw allow 80
sudo ufw allow 443
```

The firewall allows:

| Port | Purpose |
|---|---|
| 22 | SSH |
| 80 | HTTP |
| 443 | HTTPS |

> [!WARNING]
> **Network exposure**
>
> Port 8000 is not publicly exposed.
>
> The AWS Security Group also restricts SSH access to the user's IP address while allowing public HTTP and HTTPS traffic.

## TASK 10 — Install and Configure Fail2Ban

Fail2Ban was installed to help protect SSH against repeated failed login attempts.

The SSH jail was active.

Recorded configuration:

| Setting | Value |
|---|---|
| Jail | sshd |
| maxretry | 5 |
| findtime | 600 seconds |
| bantime | 600 seconds |

This means that repeated failed authentication attempts within the configured observation window can result in a temporary IP ban.

Verification:

```bash
sudo fail2ban-client status
```

Inspect SSH jail:

```bash
sudo fail2ban-client status sshd
```

## TASK 11 — Enable Unattended Upgrades

Automatic package updates were configured.

File:

```text
/etc/apt/apt.conf.d/20auto-upgrades
```

Configuration:

```text
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
```

The unattended-upgrades service was confirmed active.

This enables periodic package-list updates and unattended eligible package upgrades according to the configured APT origins.

## TASK 12 — Configure Automatic Reboot Policy

Automatic reboot after unattended upgrades was intentionally disabled.

The automatic reboot configuration remained commented out:

```text
//Unattended-Upgrade::Automatic-Reboot "false";
```

The automatic reboot time setting was also left commented.

> [!IMPORTANT]
> **Manual reboots**
>
> Reason:
>
> The server hosts a live application. Keeping reboots under manual control avoids unexpected production downtime.
>
> Security updates can still be installed automatically; reboots are performed manually when required.

## TASK 13 — Verify Certbot Renewal

Certificate renewal was tested:

```bash
sudo certbot renew --dry-run
```

The dry run completed successfully.

This helps verify that the HTTPS certificate renewal process is operational.

## TASK 14 — Configure Nginx Security Headers

The following security headers were added:

```nginx
add_header X-Frame-Options "SAMEORIGIN" always;

add_header X-Content-Type-Options "nosniff" always;

add_header Referrer-Policy "strict-origin-when-cross-origin" always;

add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;
```

These headers provide additional browser-side security controls.

## TASK 15 — Enable HSTS

The following directive was added:

```nginx
add_header Strict-Transport-Security "max-age=31536000" always;
```

The HTTPS response was checked and the HSTS header was present.

## TASK 16 — Configure Nginx Static File Serving

Nginx was configured to serve static assets directly.

Configuration:

```nginx
location /static/ {
    alias /opt/fastapi-blog/static/;
    expires 7d;
    add_header Cache-Control "public";
}
```

> [!NOTE]
> **Problem encountered: 403 Forbidden**
>
> Initially, static assets returned:
>
> ```text
> 403 Forbidden
> ```
>
> The project root had restrictive permissions:
>
> ```text
> drwxr-x--- hckrx hckrx
> ```
>
> Nginx runs under the `www-data` account and could not traverse the application directory.

### Solution: ACL permissions

Instead of using insecure broad permissions such as `chmod 777`, ACLs were used.

Commands:

```bash
sudo setfacl -m u:www-data:--x /opt/fastapi-blog

sudo setfacl -R -m u:www-data:r-X /opt/fastapi-blog/static
```

Verify readability:

```bash
sudo -u www-data test -r /opt/fastapi-blog/static/css/main.css
```

Test the static URL:

```bash
curl -I https://blawg.duckdns.org/static/css/main.css
```

Result:

```text
HTTP 200 OK
```

Static file serving was successfully configured.

## TASK 17 — Configure Uvicorn Proxy Headers

Uvicorn was configured with:

```text
--proxy-headers
--forwarded-allow-ips=127.0.0.1
```

The systemd service file was updated.

After modifying it:

```bash
sudo systemctl daemon-reload
sudo systemctl restart fastapi-blog
```

The service was confirmed active.

## TASK 18 — Check WebSocket Usage

The application was checked for WebSocket usage.

The user confirmed that WebSockets are not used in the application.

Therefore, additional WebSocket-specific Nginx proxy configuration was not required.

This task was marked:

**Not applicable.**

## TASK 19 — Configure Nginx Upload Size Limit

Initially, no explicit `client_max_body_size` directive was present.

Nginx therefore used its default request-body size limit.

The application allows uploads up to 5 MiB.

The HTTPS server block was updated with:

```nginx
client_max_body_size 5M;
```

Nginx was tested and reloaded.

Verification:

```bash
sudo nginx -T | grep -i client_max_body_size
```

## TASK 20 — Disable Directory Listing

The Nginx configuration was checked:

```bash
sudo nginx -T | grep -n -i autoindex
```

No explicit `autoindex` directive was found.

Nginx defaults to:

```nginx
autoindex off;
```

Therefore, automatic directory listing was not enabled.

## TASK 21 — Check Application Logs and Health

Application logs were inspected:

```bash
sudo journalctl -u fastapi-blog -n 50 --no-pager
```

The inspected logs showed clean application starts and shutdowns without Python tracebacks.

Some external requests attempted to access paths such as:

```text
/.git/HEAD
/.git/config
/.git/index
/.git/objects/
```

> [!WARNING]
> **Reconnaissance probes**
>
> These requests resemble automated reconnaissance probes.
>
> The observed requests returned:
>
> ```text
> 404 Not Found
> ```
>
> There was no evidence in the inspected logs that Git repository metadata was exposed.

The final service health check:

```bash
sudo systemctl is-active fastapi-blog nginx postgresql
```

All three services were active.

The website was also tested:

```bash
curl -s -o /dev/null -w "Website HTTP status: %{http_code}\n" https://blawg.duckdns.org/
```

Result:

```text
Website HTTP status: 200
```

## TASK 22 — Check Disk Usage and Remove Old Repository Clone

Disk usage was checked using:

```bash
df -h
```

Recorded root filesystem (historical snapshot):

| Metric | Value |
|---|---|
| Total | 8.6 GiB |
| Used | 3.5 GiB |
| Available | 5.1 GiB |
| Usage | 41% |

An older repository clone was also found under:

```text
/home/ubuntu/learning-FastAPI
```

The live application was located separately at:

```text
/opt/fastapi-blog
```

The old clone was confirmed to belong to the ubuntu account and to use the expected GitHub repository as its origin.

After confirming it was not the live production application, the old clone was removed.

Command used:

```bash
rm -rf /home/ubuntu/learning-FastAPI
```

> [!CAUTION]
> **Destructive command**
>
> The production application under `/opt/fastapi-blog` remained untouched.

## TASK 23 — Check Inode Usage

Inode usage was checked:

```bash
df -i
```

Recorded root filesystem usage (historical snapshot):

| Metric | Value |
|---|---|
| Inodes used | 150,927 |
| Inodes free | 978,033 |
| Inode usage | 14% |

Inodes store filesystem metadata associated with files and directories.

A filesystem can run out of inodes even when it still has free storage space.

The recorded usage was healthy.

## TASK 24 — Check RAM and Configure Swap

Memory usage was checked using:

```bash
free -h
```

Before swap configuration, the recorded output was approximately:

```text
Mem:  1.9Gi total
      537Mi used
      665Mi free
      903Mi buff/cache
      1.3Gi available

Swap: 0B
```

The server initially had no swap space.

A 1 GiB swap file was created.

### Create swap file

```bash
sudo fallocate -l 1G /swapfile
```

Set restrictive permissions:

```bash
sudo chmod 600 /swapfile
```

Initialize swap:

```bash
sudo mkswap /swapfile
```

Enable swap:

```bash
sudo swapon /swapfile
```

Verify:

```bash
swapon --show
free -h
```

### Make swap persistent

The following entry was added to `/etc/fstab`:

```text
/swapfile none swap sw 0 0
```

Then systemd was reloaded:

```bash
sudo systemctl daemon-reload
```

Final verification showed:

```text
/swapfile file 1024M 0B PRIO -1
```

The server now has 1 GiB of configured swap space.

Swap provides additional memory pressure tolerance, but it is not a replacement for physical RAM.

## TASK 25 — Final Health Audit

The final audit checked the following services:

```bash
sudo systemctl is-active fastapi-blog nginx postgresql fail2ban
```

All four services were reported active.

The website was checked:

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://blawg.duckdns.org/
```

Result:

```text
200
```

Disk, inode and memory checks had also been completed.

**Final result: All 25 server-hardening checklist tasks were completed or explicitly marked not applicable.**

---

# 10. IMPORTANT DEPLOYMENT ISSUES AND RESOLUTIONS

This section consolidates the major issues encountered during deployment.

> [!NOTE]
> **Issue 1 — Python package/module path mismatch**
>
> **Problem:**
>
> The project package layout referenced `vid_17` while the intended deployment version was `vid_18`.
>
> This caused inconsistencies in the package structure and imports.
>
> **Resolution:**
>
> The package directory was aligned with the intended `vid_18` structure, and the required package initializer was restored or added.
>
> **Lesson:**
>
> Always verify the package layout and import paths before synchronizing dependencies or launching the application.

> [!NOTE]
> **Issue 2 — Git working tree and lockfile conflict**
>
> **Problem:**
>
> A checkout or clone synchronization attempt encountered a modified `uv.lock` and an untracked package initializer.
>
> This complicated dependency synchronization.
>
> **Resolution:**
>
> The conflicted clone was removed and a fresh clone of the intended `video_18` branch was used.
>
> **Lesson:**
>
> Check Git status before changing branches or deleting a checkout. Never delete a directory until its purpose and ownership have been confirmed.

> [!NOTE]
> **Issue 3 — Static files returned 403 Forbidden**
>
> **Problem:**
>
> Nginx could not traverse the application root directory to reach static assets.
>
> **Resolution:**
>
> Used ACLs to grant the `www-data` account only the required permissions.
>
> **Lesson:**
>
> Use targeted filesystem permissions instead of `chmod 777`.

> [!NOTE]
> **Issue 4 — HTTP 405 during curl header test**
>
> **Problem:**
>
> The command:
>
> ```bash
> curl -I https://blawg.duckdns.org
> ```
>
> returned HTTP 405.
>
> **Cause:**
>
> `curl -I` sends a HEAD request. The application route did not support HEAD, even though normal GET requests worked.
>
> **Resolution:**
>
> Used a GET-based HTTP status check and separately inspected response headers.
>
> **Lesson:**
>
> A failed HEAD request does not necessarily mean the website is unavailable.

> [!NOTE]
> **Issue 5 — HSTS header missing**
>
> **Problem:**
>
> The initial HTTPS response did not include the Strict-Transport-Security header.
>
> **Resolution:**
>
> Added the HSTS directive to the HTTPS server block, validated Nginx configuration and reloaded Nginx.
>
> **Lesson:**
>
> Always verify actual HTTP response headers rather than assuming a configuration change succeeded.

> [!NOTE]
> **Issue 6 — Nginx upload limit mismatch**
>
> **Problem:**
>
> Nginx's default 1 MB request-body limit was lower than the application's 5 MiB upload limit.
>
> **Resolution:**
>
> Configured:
>
> ```nginx
> client_max_body_size 5M;
> ```
>
> **Lesson:**
>
> Reverse-proxy restrictions and application-level limits must be aligned.

> [!NOTE]
> **Issue 7 — No swap space**
>
> **Problem:**
>
> The EC2 instance initially had no swap.
>
> **Resolution:**
>
> Created a persistent 1 GiB swap file.
>
> **Lesson:**
>
> Monitor memory usage and provide a suitable memory-pressure fallback, while remembering that swap is slower than RAM.

> [!NOTE]
> **Issue 8 — Duplicate repository clone**
>
> **Problem:**
>
> An older clone existed in `/home/ubuntu/learning-FastAPI`, while the production application was in `/opt/fastapi-blog`.
>
> **Resolution:**
>
> Confirmed the old clone's remote and ownership, then removed it.
>
> **Lesson:**
>
> Keep development checkouts and production application directories clearly separated.

> [!NOTE]
> **Issue 9 — External reconnaissance requests**
>
> **Problem:**
>
> Logs contained requests for Git metadata paths such as `/.git/config` and `/.git/HEAD`.
>
> **Resolution:**
>
> The inspected requests returned 404 responses. No evidence of repository metadata exposure was found in those logs.
>
> **Lesson:**
>
> Monitor access logs and ensure source-control metadata is never exposed through the public web root.

---

# 11. FINAL DEPLOYMENT VERIFICATION

The following commands are useful for checking the deployed application.

## Check all important services

```bash
sudo systemctl is-active fastapi-blog nginx postgresql fail2ban
```

## Check FastAPI application logs

```bash
sudo journalctl -u fastapi-blog -n 50 --no-pager
```

## Check Nginx configuration

```bash
sudo nginx -t
```

## Inspect Nginx security headers

```bash
sudo nginx -T | grep -i strict-transport-security
```

## Inspect upload size limit

```bash
sudo nginx -T | grep -i client_max_body_size
```

## Check website availability

```bash
curl -s -o /dev/null -w "HTTP status: %{http_code}\n" https://blawg.duckdns.org/
```

## Check static assets

```bash
curl -I https://blawg.duckdns.org/static/css/main.css
```

## Check disk usage

```bash
df -h
```

## Check inode usage

```bash
df -i
```

## Check RAM and swap

```bash
free -h
swapon --show
```

---

# 12. FUTURE IMPROVEMENTS

> [!TIP]
> **Planned work**
>
> The deployment is operational, but several improvements are planned.

## 12.1 Dockerization

The next major milestone is to migrate the deployment architecture to Docker.

The planned architecture includes:

- Dockerizing the FastAPI application.
- Running PostgreSQL in a Docker container.
- Using Docker Compose to manage application services.
- Configuring persistent volumes for database data.
- Managing environment variables securely.
- Configuring service dependencies and health checks.
- Maintaining a production-ready reverse proxy and HTTPS setup.

> [!CAUTION]
> **Protect the live deployment**
>
> The current live deployment should remain untouched until the Docker deployment has been tested and a migration plan is ready.

## 12.2 Automated PostgreSQL Backups

Automated database backups will be implemented during the Docker deployment.

Planned architecture:

```text
PostgreSQL Container
        |
        |
   Scheduled Job
        |
        |
     pg_dump
        |
        |
 Compression
        |
        |
   AWS S3 Storage
```

Planned features:

- Daily PostgreSQL logical backups using `pg_dump`.
- Compression of backup files.
- Secure upload to S3.
- Appropriate encryption.
- Retention policy.
- Automated cleanup of expired backups.
- Backup success/failure logging.
- Periodic restore testing.

Initial retention proposal:

- 7 daily backups.
- 4 weekly backups.

A separate S3 backup destination or a dedicated backup prefix will be considered.

The existing EC2 IAM role only has confirmed limited profile-image permissions. Backup permissions must be configured separately using least privilege.

### Why backups are necessary

> [!CAUTION]
> **A live database is not a backup**
>
> A live database is not a backup.
>
> Backups protect against:
>
> - Accidental deletion.
> - Failed database migrations.
> - Data corruption.
> - Application bugs that overwrite data.
> - EC2 instance loss.
> - Storage failure.
>
> A Docker volume alone is not a backup because it may be lost with the underlying host or storage.

### Recovery testing

Backups will be tested by restoring them into a separate database or environment.

A backup that has never been restored is not a fully verified recovery solution.

### Profile image protection

PostgreSQL dumps do not include images stored in S3.

The S3 profile-image storage therefore needs its own recovery strategy, potentially using versioning and lifecycle policies.

## 12.3 Monitoring and Observability

Potential future additions:

- CPU and RAM monitoring.
- Disk-space alerts.
- Application uptime monitoring.
- PostgreSQL monitoring.
- Nginx access and error log analysis.
- Centralized application logging.
- Alerting for failed backups.

## 12.4 Deployment Automation

Potential future improvements:

- GitHub Actions-based CI/CD.
- Automated testing before deployment.
- Controlled production releases.
- Rollback procedures.
- Docker image versioning.
- Automated deployment health checks.

---

# 13. SECURITY AND OPERATIONAL LESSONS

The deployment provided practical experience with production server administration.

Key lessons:

1. A production application should run under a dedicated non-root Linux user.
2. Public traffic should enter through a reverse proxy rather than directly reaching Uvicorn.
3. Firewall rules should expose only necessary ports.
4. SSH should use secure authentication and disable direct root login.
5. Automatic security updates reduce the risk of outdated packages.
6. Fail2Ban helps mitigate repeated SSH authentication attempts.
7. HTTPS certificates must have a verified renewal process.
8. Security headers provide additional browser-side protection.
9. Static assets should be served efficiently without broad filesystem permissions.
10. Nginx and application upload limits must be aligned.
11. Application services should be managed through systemd.
12. Logs are essential for diagnosing production problems.
13. Disk, inode, RAM and swap usage should be monitored.
14. Database migrations must be treated carefully in production.
15. A live database must have an independent backup and tested recovery process.

---

# 14. FINAL DEPLOYMENT SUMMARY

The FastAPI Blog was successfully deployed to an AWS EC2 instance running Ubuntu 26.04.1 LTS.

The production architecture uses:

- FastAPI for backend application logic.
- Uvicorn as the ASGI server.
- Nginx as the reverse proxy and static file server.
- PostgreSQL as the production database.
- Alembic for schema migrations.
- Amazon S3 for profile image storage.
- DuckDNS for domain resolution.
- Let's Encrypt and Certbot for HTTPS.
- systemd for persistent application process management.
- UFW for host firewall management.
- Fail2Ban for SSH intrusion prevention.
- Unattended Upgrades for eligible automatic package updates.

The application is publicly accessible at:

**https://blawg.duckdns.org**

The 25-task server-hardening checklist was completed, with WebSocket configuration marked not applicable.

The final health audit confirmed that:

- FastAPI application service was active.
- Nginx was active.
- PostgreSQL was active.
- Fail2Ban was active.
- The public website returned HTTP 200.
- Static assets were accessible.
- Disk, inode, RAM and swap checks were completed.

Automated PostgreSQL backups and Docker-based deployment are planned for the next infrastructure milestone.

**DOCUMENT END**

*This document is a consolidated technical record reconstructed from the available deployment notes. Historical measurements are snapshots, not live server readings. Commands and configurations should be checked against the actual production server before reuse. Initial provisioning details and exact IAM policy JSON that were not captured have intentionally not been invented.*
