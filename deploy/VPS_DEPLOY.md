# PuTTY (Linux VPS) Deployment Guide — `vedicmarg.internkatta.com`

This guide deploys the Kundli Portal on a Linux VPS via PuTTY using:
- **Nginx** (reverse proxy + HTTPS via Certbot)
- **Docker Compose** (FastAPI backend on `127.0.0.1:5122`, Next.js frontend on `127.0.0.1:3000`)
- **MongoDB Atlas** (configured in `backend/.env`)
- **Cashfree Sandbox** (`https://vedicmarg.internkatta.com/api/payments/webhooks/cashfree`)

---

## 1. Prerequisites (DNS & MongoDB Atlas)

1. **DNS:** Point an `A` record for `vedicmarg.internkatta.com` to your VPS public IPv4 address.
2. **MongoDB Atlas Network Access:** Add your VPS public IP address to **Network Access → IP Access List** in MongoDB Atlas (otherwise backend startup/requests will time out connecting to Atlas).

---

## 2. Install Docker, Nginx, and Certbot on the VPS (PuTTY)

On Ubuntu/Debian:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y git nginx certbot python3-certbot-nginx ca-certificates curl

# Install Docker Engine + Compose plugin
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
# Log out and reconnect PuTTY (or run `newgrp docker`) before running docker commands
```

---

## 3. Deploy the Code and `backend/.env`

```bash
sudo mkdir -p /opt/kundli
sudo chown -R $USER:$USER /opt/kundli
cd /opt/kundli

git clone https://github.com/csvc10a27veer-lang/KUNDLI.git .
```

Because `backend/.env` is gitignored, copy your local `backend/.env` to `/opt/kundli/backend/.env` (e.g. via `pscp`/WinSCP or `nano /opt/kundli/backend/.env`).

Verify `backend/.env` has:
- `ENVIRONMENT=production`
- `PORT=5122`
- `CORS_ORIGINS=https://vedicmarg.internkatta.com`
- `COOKIE_SECURE=true`
- `FRONTEND_PUBLIC_URL=https://vedicmarg.internkatta.com`
- `CASHFREE_NOTIFY_URL=https://vedicmarg.internkatta.com/api/payments/webhooks/cashfree`

> **Note:** Keep `COOKIE_SECURE=true` only after enabling HTTPS with Certbot in Step 5. If you test temporarily over plain `http://`, set `COOKIE_SECURE=false` and `CORS_ORIGINS=http://vedicmarg.internkatta.com` until SSL is active.

---

## 4. Start Backend & Frontend Containers

```bash
cd /opt/kundli
docker compose up -d --build
docker compose ps
```

Check backend health locally on the VPS:

```bash
curl -s http://127.0.0.1:5122/api/health
```

Create the initial admin account (if not already present in Atlas):

```bash
docker compose exec backend python -m app.cli create-user \
  --username admin \
  --email admin@internkatta.com \
  --full-name "Portal Administrator" \
  --role admin
```

---

## 5. Configure Nginx & Enable HTTPS (Certbot)

```bash
sudo cp /opt/kundli/deploy/nginx/vedicmarg.internkatta.com.conf /etc/nginx/sites-available/vedicmarg.internkatta.com.conf
sudo ln -sf /etc/nginx/sites-available/vedicmarg.internkatta.com.conf /etc/nginx/sites-enabled/vedicmarg.internkatta.com.conf
sudo nginx -t
sudo systemctl reload nginx

# Issue TLS certificate and auto-configure HTTPS redirect in Nginx:
sudo certbot --nginx -d vedicmarg.internkatta.com
```

Open firewall ports if UFW is enabled:

```bash
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw status
```

---

## 6. Post-Deploy Verification

1. Open `https://vedicmarg.internkatta.com` and verify `https://vedicmarg.internkatta.com/api/health` returns `{"status":"ok",...}`.
2. Sign in at `https://vedicmarg.internkatta.com/login` (confirms `HttpOnly; Secure` session cookies work behind Nginx).
3. In the **Cashfree Sandbox Dashboard**, ensure the webhook endpoint is `https://vedicmarg.internkatta.com/api/payments/webhooks/cashfree` and test a sandbox checkout.

---

## Useful Operations Commands

```bash
# View logs
docker compose logs -f backend frontend

# Rebuild and restart after pulling updates
git pull
docker compose up -d --build
```
