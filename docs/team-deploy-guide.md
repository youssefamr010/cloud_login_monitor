# Team Quick-Start & Deployment Guide

This guide lets any team member extract the project archive and deploy **all four stages** (VM, Containers, Kubernetes, Hybrid), verify them with `scripts/verify.sh`, record the remaining measurements, and present the project.

---

## 1. What Is Inside This Package

```text
login-monitor/
├── README.md                  # Full project overview, architecture, and measurement summary
├── .gitignore                 # Excludes venv/, __pycache__/, .env, *.zip
├── .gitattributes             # Enforces LF line endings on *.sh scripts
├── login-monitor/             # Flask application + Dockerfile + requirements.txt
│   ├── app.py                 # Routes: / (login), /admin (flagged + history), /health
│   ├── Dockerfile             # python:3.12-slim container image
│   └── requirements.txt       # flask, psycopg2-binary
├── deploy/                    # Stage 1 (VM) service and reverse-proxy configs
│   ├── login-monitor.service  # systemd unit (gunicorn --preload -w 2)
│   └── nginx-login-monitor.conf
├── k8s/
│   ├── stage3/                # In-cluster PostgreSQL (PVC) + 2-replica Flask Deployment + NodePort
│   └── stage4/                # Hybrid Flask Deployment pointing to VM PostgreSQL via ConfigMap
├── scripts/
│   └── verify.sh              # Smoke test: /health, 5 failed logins -> /admin flag, demo login
└── docs/
    ├── proposal.md            # Course project proposal
    ├── presentation.md        # 8-slide deck (Markdown, readable on GitHub)
    ├── presentation.html      # Interactive 8-slide browser presentation (arrow keys)
    ├── vm-install.md          # Detailed Stage 1 (VM) + Stage 4 DB prep steps
    ├── k8s-steps.md           # Detailed Stage 3 (Kubernetes) + Stage 4 (Hybrid) steps
    ├── measurements.md        # Measurement procedure + 4-stage results table
    ├── contributions.md       # D7 team contribution table (fill before submission)
    └── team-deploy-guide.md   # This quick-start guide
```

---

## 2. View the Proposal & Presentation

- **Proposal:** Open `docs/proposal.md`
- **Interactive Slides:** Double-click `docs/presentation.html` (opens in Chrome/Edge/Firefox; use `←` and `→` keys or buttons to navigate)
- **Markdown Slides (GitHub-friendly):** Open `docs/presentation.md`

---

## 3. Deploy Each Stage (Tested Commands)

> Run on an Ubuntu, Debian, or Kali Linux VM/machine you own (`2 CPU, 2-4 GB RAM, 20 GB disk`).  
> Demo credentials: `demo` / `demo123`. Database password: `postgres` (lab only).

### Stage 1 — Virtual Machine (Ubuntu / Debian / Kali)

1. Install packages and set up PostgreSQL:
   ```bash
   sudo apt update && sudo apt install -y python3 python3-venv python3-pip nginx postgresql git
   sudo systemctl enable --now postgresql
   sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'postgres';"
   sudo -u postgres createdb loginmonitor
   ```
2. Place the project in `/opt/login-monitor`, create the venv, and set permissions:
   ```bash
   sudo mkdir -p /opt/login-monitor
   sudo cp -r ./* /opt/login-monitor/
   sudo python3 -m venv /opt/login-monitor/venv
   sudo /opt/login-monitor/venv/bin/pip install -r /opt/login-monitor/login-monitor/requirements.txt gunicorn
   sudo chmod -R a+rX /opt/login-monitor
   ```
3. Enable `systemd` service and Nginx reverse proxy:
   ```bash
   sudo cp /opt/login-monitor/deploy/login-monitor.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now login-monitor

   sudo cp /opt/login-monitor/deploy/nginx-login-monitor.conf /etc/nginx/sites-available/login-monitor
   sudo ln -sf /etc/nginx/sites-available/login-monitor /etc/nginx/sites-enabled/login-monitor
   sudo rm -f /etc/nginx/sites-enabled/default
   sudo nginx -t && sudo systemctl enable --now nginx && sudo systemctl reload nginx
   sleep 1
   ```
4. Verify:
   ```bash
   chmod +x /opt/login-monitor/scripts/verify.sh
   /opt/login-monitor/scripts/verify.sh http://127.0.0.1
   ```
   Open `http://<VM_IP>/` and `http://<VM_IP>/admin` in your browser.

---

### Stage 2 — Docker Containers

> If running on the same VM as Stage 1, pause `login-monitor` first (`sudo systemctl stop login-monitor`) so port `8000` is free.

```bash
sudo systemctl enable --now docker
sudo docker network create loginnet
sudo docker volume create pgdata

sudo docker run -d --name db --network loginnet \
  -v pgdata:/var/lib/postgresql/data \
  -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=loginmonitor \
  postgres:16

sudo docker build -t login-monitor ./login-monitor
sudo docker run -d --name app --network loginnet -p 8000:8000 login-monitor
sleep 4
./scripts/verify.sh http://127.0.0.1:8000
```

**Persistence test:** Remove and recreate both containers (`sudo docker rm -f db app`), re-run the two `docker run` commands above with `-v pgdata:/var/lib/postgresql/data`, and verify `/admin` still shows `bruteforce_test`.

**Clean up Stage 2 (keep the built images for Stage 3/4):**
```bash
sudo docker rm -f app db
sudo docker network rm loginnet
sudo docker volume rm pgdata
```

---

### Stage 3 — Kubernetes (`minikube` + `kubectl`)

> Works inside Linux VMs without Hyper-V/KVM by using `--driver=docker`.

1. Install `kubectl` and `minikube` (Linux x86_64) if not already installed:
   ```bash
   curl -fsSLO "https://dl.k8s.io/release/$(curl -fsSL https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
   sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl && rm -f kubectl
   curl -fsSLO https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
   sudo install minikube-linux-amd64 /usr/local/bin/minikube && rm -f minikube-linux-amd64
   sudo usermod -aG docker $USER
   ```
2. Start `minikube`, enable `metrics-server`, load images, and deploy:
   ```bash
   sg docker -c "minikube start --driver=docker --memory=1800mb"
   sg docker -c "minikube addons enable metrics-server"
   sg docker -c "minikube image load login-monitor:latest"
   sg docker -c "minikube image load postgres:16"

   time bash -c 'kubectl apply -f k8s/stage3/ && kubectl wait --for=condition=ready pod -l app=db --timeout=120s && kubectl wait --for=condition=ready pod -l app=login-monitor --timeout=120s'
   kubectl get pods
   ```
3. Test & verify:
   ```bash
   APP_URL=$(sg docker -c "minikube service login-monitor --url")
   ./scripts/verify.sh "$APP_URL"
   kubectl delete pod -l app=login-monitor --field-selector=status.phase=Running   # or delete one pod name to verify self-healing
   kubectl scale deployment login-monitor --replicas=4
   ```

---

### Stage 4 — Hybrid (PostgreSQL on VM + App Pods on Kubernetes)

1. Expose PostgreSQL on the VM (`cloud-server-01`):
   ```bash
   PGCONF=$(sudo -u postgres psql -tAc "SHOW config_file;")
   sudo sed -i "s/^#\?listen_addresses.*/listen_addresses = '*'/" "$PGCONF"
   PGHBA=$(sudo -u postgres psql -tAc "SHOW hba_file;")
   # allow only the minikube/Docker networks (not the whole internet):
for NET in 192.168.49.0/24 172.17.0.0/16; do sudo grep -q "$NET" "$PGHBA" || echo "host all all $NET scram-sha-256" | sudo tee -a "$PGHBA"; done
   sudo systemctl restart postgresql
   sudo ss -tlnp | grep 5432
   ```
2. Remove Stage 3 in-cluster manifests and update `k8s/stage4/app.yaml` with your real `VM_IP`:
   ```bash
   kubectl delete -f k8s/stage3/
   sed -i "s/REPLACE_WITH_VM_IP/<YOUR_VM_IP>/" k8s/stage4/app.yaml
   time bash -c 'kubectl apply -f k8s/stage4/ && kubectl wait --for=condition=ready pod -l app=login-monitor --timeout=120s'
   APP_URL=$(sg docker -c "minikube service login-monitor --url")
   ./scripts/verify.sh "$APP_URL"
   ```

---

## 4. Pushing This Repository Cleanly to GitHub

To replace the old zip upload on GitHub with the unpacked project files:

```bash
git clone https://github.com/OmarRady902/login-monitor.git repo-push
cd repo-push
git rm -f login-monitor-final.zip
# Copy all files from the extracted login-monitor folder into repo-push/
git add -A
git commit -m "Unpack project files, add presentation, verify script, and Stage 1-2 measurements"
git push origin main
```

> Note: Push from the repository owner (`OmarRady902`) or a collaborator account with **Contents: Read & write** permissions.
