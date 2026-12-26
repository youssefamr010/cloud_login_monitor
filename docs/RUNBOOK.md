# Runbook: everything the team must do by hand, step by step

Work through the phases in order. After each phase, **send the screenshots listed** (names in `evidence/README.md`) and paste any error text. Commands are meant to be copied as they are. Run everything on machines your team owns.

Conventions: `VM` = the Ubuntu Server virtual machine. `$` lines are commands. "Expect" shows what correct output looks like.

---

## Phase 0: Prepare (once)

1. Install VirtualBox on the host and create the VM: **Ubuntu Server 22.04 or 24.04**, 2 CPU, 2-4 GB RAM, 20 GB disk. Network: **Bridged adapter** (or NAT + host-only). Name it `cloud-server-01`.
2. In the VM, get the code (pick one):
   ```bash
   git clone https://github.com/OmarRady902/login-monitor.git ~/login-monitor-repo
   cd ~/login-monitor-repo          # all commands below are run from here unless stated
   ```
   or copy the unzipped project folder into the VM.
3. Find the VM IP and write it down as `VM_IP`:
   ```bash
   ip -brief a        # the address on enp0s3 / eth0, e.g. 192.168.1.50
   ```

> Screenshots **S01** (VirtualBox manager showing the VM and its settings) and **S02** (`lsb_release -a` + `ip -brief a` in the VM).

---

## Phase 1: Stage 1, Virtual machine (Checkpoint 1)

Follow `docs/vm-install.md` exactly; the commands are repeated here.

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip nginx postgresql git
sudo systemctl enable --now postgresql
sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'postgres';"
sudo -u postgres createdb loginmonitor

sudo mkdir -p /opt/login-monitor
sudo cp -r ./* /opt/login-monitor/
sudo python3 -m venv /opt/login-monitor/venv
sudo /opt/login-monitor/venv/bin/pip install -r /opt/login-monitor/login-monitor/requirements.txt gunicorn
sudo chmod -R a+rX /opt/login-monitor

sudo cp /opt/login-monitor/deploy/login-monitor.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now login-monitor
curl -I http://127.0.0.1:8000        # Expect: HTTP/1.1 200 OK

sudo cp /opt/login-monitor/deploy/nginx-login-monitor.conf /etc/nginx/sites-available/login-monitor
sudo ln -sf /etc/nginx/sites-available/login-monitor /etc/nginx/sites-enabled/login-monitor
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl enable --now nginx && sudo systemctl reload nginx
```

Verify:
```bash
chmod +x scripts/*.sh
scripts/verify.sh http://127.0.0.1         # Expect: PASS, PASS
```
From the **host** browser open `http://VM_IP/` and `http://VM_IP/admin`. Type a wrong username 5 times; `/admin` lists it under Suspicious accounts.

Persistence: `sudo reboot`, wait, open `/admin` again: the attempts are still there.

Save text evidence: `sudo scripts/collect-evidence.sh stage1`

> Send **S03** (`systemctl status login-monitor` and `nginx`), **S04** (host browser: login page at `http://VM_IP/`), **S05** (host browser: `/admin` with the flagged account), **S06** (`/admin` again after the reboot), **S07** (`verify.sh` output).

**TA question to be ready for:** What is the role of the hypervisor?

---

## Phase 2: Stage 2, Containers (Checkpoint 1)

If the VM service uses port 8000, stop it first: `sudo systemctl stop login-monitor`.

Install Docker if missing:
```bash
sudo apt install -y docker.io
sudo systemctl enable --now docker
sudo usermod -aG docker $USER && newgrp docker
```
Run (from the repo root):
```bash
docker network create loginnet
docker volume create pgdata
docker run -d --name db --network loginnet \
  -v pgdata:/var/lib/postgresql/data \
  -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=loginmonitor postgres:16
docker build -t login-monitor ./login-monitor
docker run -d --name app --network loginnet -p 8000:8000 login-monitor
sleep 5
scripts/verify.sh http://127.0.0.1:8000
```
Prove the Docker-network + volume requirement:
```bash
docker ps
docker network inspect loginnet --format '{{range .Containers}}{{.Name}} {{.IPv4Address}}{{println}}{{end}}'
docker volume ls | grep pgdata
```
**Strong persistence test** (destroys both containers, keeps the volume):
```bash
docker rm -f db app
docker run -d --name db --network loginnet -v pgdata:/var/lib/postgresql/data \
  -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=loginmonitor postgres:16
sleep 10
docker run -d --name app --network loginnet -p 8000:8000 login-monitor
```
Open `http://localhost:8000/admin` (or `http://VM_IP:8000/admin`): the old attempts are still listed.

Save text evidence: `scripts/collect-evidence.sh stage2`

> Send **S08** (`docker build` ending + `docker ps` with both containers), **S09** (network inspect + volume ls), **S10** (browser `/admin` flagged account), **S11** (`/admin` after `rm -f` and recreate).

**TA questions:** Difference between an image and a container? Why is the data in a volume?

---

## Phase 3: Stage 3, Kubernetes (Checkpoint 2)

Keep the `login-monitor` image built in Phase 2 (`docker images`). Remove the Stage 2 containers (not the image) to free resources: `docker rm -f app db`.

Install the tools:
```bash
curl -fsSLO "https://dl.k8s.io/release/$(curl -fsSL https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl && rm -f kubectl
curl -fsSLO https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
sudo install minikube-linux-amd64 /usr/local/bin/minikube && rm -f minikube-linux-amd64
```
Start and deploy:
```bash
minikube start --driver=docker --memory=1800mb
minikube addons enable metrics-server
minikube image load login-monitor:latest
minikube image load postgres:16
kubectl apply -f k8s/stage3/
kubectl wait --for=condition=ready pod -l app=db --timeout=180s
kubectl wait --for=condition=ready pod -l app=login-monitor --timeout=180s
kubectl get deploy,pods,svc,pvc -o wide
```
Expect: Deployment `login-monitor` 2/2, two app Pods `Running 1/1`, one `db` Pod, Service `login-monitor` NodePort.

Open it: `minikube service login-monitor --url` and use that URL in the browser (on a VM without a desktop, use `curl <url>/health` and `scripts/verify.sh <url>`).

**Self-healing demo** (two terminals):
```bash
# terminal 2
kubectl get pods -w
# terminal 1
kubectl delete pod $(kubectl get pods -l app=login-monitor -o name | head -1)
```
Expect: one Pod goes `Terminating`, a new one appears and becomes `Running`; the Service keeps answering.

**Scaling demo** (one command):
```bash
kubectl scale deployment login-monitor --replicas=4
kubectl get pods
kubectl scale deployment login-monitor --replicas=2      # back to two
```
**Database persistence in the cluster:**
```bash
kubectl delete pod -l app=db
kubectl wait --for=condition=ready pod -l app=db --timeout=120s
scripts/verify.sh "$(minikube service login-monitor --url | head -1)"   # then check /admin still has old data
```
Save text evidence: `scripts/collect-evidence.sh stage3`

> Send **S12** (`minikube status` + `kubectl get nodes`), **S13** (`kubectl get deploy,pods,svc,pvc`, two replicas Running), **S14** (the `get pods -w` self-healing: old Pod terminating, new Pod running), **S15** (scale to 4, `kubectl get pods` shows 4), **S16** (service URL in a browser or verify.sh PASS).

If a manifest shows `ImagePullBackOff`/`ErrImageNeverPull`: the image was not loaded; rerun `minikube image load login-monitor:latest` and `minikube image ls | grep login`.

**TA questions:** What replaced the deleted Pod? What does the Service do?

---

## Phase 4: Stage 4, Hybrid (Checkpoint 3)

Design: database on the VM (Stage 1 PostgreSQL), application = the Stage 2 image running as the Stage 3 Deployment, now pointing to `VM_IP`. If minikube runs inside the same VM, tell the teaching assistant: this is the "accepted alternative" in the project document.

1. **Open PostgreSQL on the VM to the cluster only** (on the VM):
   ```bash
   PGCONF=$(sudo -u postgres psql -tAc "SHOW config_file;")
   sudo sed -i "s/^#\?listen_addresses.*/listen_addresses = '*'/" "$PGCONF"
   PGHBA=$(sudo -u postgres psql -tAc "SHOW hba_file;")
   for NET in 192.168.49.0/24 172.17.0.0/16; do sudo grep -q "$NET" "$PGHBA" || echo "host all all $NET scram-sha-256" | sudo tee -a "$PGHBA"; done
   sudo systemctl restart postgresql
   sudo ss -tlnp | grep 5432          # Expect: 0.0.0.0:5432
   sudo ufw status                     # if active: sudo ufw allow from 192.168.49.0/24 to any port 5432
   ```
   If the VM was set up with the SCRAM password before step 1 and `psql` later says "password authentication failed", re-run `sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'postgres';"`.
2. **Test from inside the cluster** (this is what proves connectivity; do it before deploying):
   ```bash
   kubectl run pgtest --rm -it --restart=Never --image=postgres:16 --env PGPASSWORD=postgres -- \
     psql -h VM_IP -U postgres -d loginmonitor -c "select count(*) from attempts;"
   ```
   Expect a number (an error `could not connect` means network/firewall; `no pg_hba.conf entry` means the subnet rule is missing: `kubectl get nodes -o wide` shows the node IP; add its /24).
3. **Remove the in-cluster DB and deploy the hybrid manifest:**
   ```bash
   kubectl delete -f k8s/stage3/
   sed -i "s/REPLACE_WITH_VM_IP/VM_IP/" k8s/stage4/app.yaml     # use the real address, e.g. 192.168.1.50
   kubectl apply -f k8s/stage4/
   kubectl wait --for=condition=ready pod -l app=login-monitor --timeout=180s
   kubectl get pods,svc -o wide
   kubectl get configmap login-monitor-config -o yaml | grep DB_HOST
   ```
4. **Show it works and that data lives on the VM:**
   ```bash
   scripts/verify.sh "$(minikube service login-monitor --url | head -1)" hybrid_test
   kubectl delete pods -l app=login-monitor
   kubectl wait --for=condition=ready pod -l app=login-monitor --timeout=180s
   ```
   Open `/admin`: `hybrid_test` is still listed. Also on the VM: `sudo -u postgres psql loginmonitor -c "select username,success,at from attempts order by id desc limit 5;"` shows the same rows.

Save text evidence: `scripts/collect-evidence.sh stage4`

> Send **S17** (the `pgtest` result from inside the cluster), **S18** (`kubectl get pods` + `DB_HOST` line), **S19** (browser `/admin` through the Kubernetes Service), **S20** (after `kubectl delete pods`: new Pods Running and data still listed), **S21** (the VM-side `psql` query showing the same rows).

**TA questions:** Why is the database on a virtual machine? How does the application find it?

---

## Phase 5: Measurements for Table 7

Do every measurement 3 times and record units. Pending cells: Kubernetes and Hybrid, plus a better VM memory number.

| Cell | Commands | Notes |
|---|---|---|
| Time to start, Kubernetes | `scripts/measure.sh k8s` | prints 3 runs + average |
| Time to start, Hybrid | `scripts/measure.sh hybrid` | requires VM IP already in `k8s/stage4/app.yaml`; restore Stage 4 afterwards with `kubectl apply -f k8s/stage4/` |
| Disk, Kubernetes | `minikube ssh -- df -h /` and `minikube ssh -- "sudo du -sh /var/lib/docker /var/lib/minikube"` ; `docker images` for the 2 images | report the used amount of the minikube node and the image sizes |
| Disk, Hybrid | same as Kubernetes for the app image + `sudo du -sh /var/lib/postgresql` on the VM | in the hybrid only the app image is in the cluster; the DB data is on the VM |
| Memory idle, Kubernetes | `kubectl top pods` (wait 1-2 min after start) | add app Pods + db Pod |
| Memory idle, Hybrid | `kubectl top pods` for app Pods; on the VM: `ps -eo rss,comm \| awk '/postgres/ {s+=$1} END {printf "%.1f MiB\n", s/1024}'` | add both |
| **Memory idle, VM (re-measure for fairness)** | on the VM with only the service running: `ps -eo rss,comm \| awk '/gunicorn\|postgres\|nginx/ {s+=$1} END {printf "%.1f MiB\n", s/1024}'` | RSS double-counts shared pages, so say "approximate". Keep the old `free -m` number too and explain the difference |
| Behaviour when app stopped, Kubernetes | `kubectl delete pod <app pod>`, then `kubectl get pods`; and `kubectl scale deployment login-monitor --replicas=0` then back to 2 | deleted Pod is replaced in seconds; only an explicit scale-to-0 leaves it down |
| Behaviour when app stopped, Hybrid | same as Kubernetes; also `sudo systemctl stop postgresql` on the VM and watch `/health` return 503 | shows the VM database is a single point of failure |
| Effort for four copies, Kubernetes | `kubectl scale deployment login-monitor --replicas=4` | 1 command |
| Effort for four copies, Hybrid | same | 1 command (plus the DB on the VM serves all four) |

Write the numbers in `docs/measurements.md` and the README table (or send them to me and I will update both).

> Send the terminal output (screenshot or pasted text) of each measurement as **M01...** (any order; tell me which cell it is for).

---

## Phase 6: Team and submission items

- **GitHub history (Teamwork mark):** every member makes real commits (their own docs/measurements, not empty ones). Send **T01**: screenshot of the repository's commit/contributor page.
- **D7:** fill in `docs/contributions.md` honestly (one row per member: what they did, which stage). Each member also writes a short confidential peer evaluation for the course team (format announced by the course team).
- **D6 video:** record about 3 minutes following `docs/video-script.md`.
- **D5 demo:** every member presents a segment or answers a question; rehearse the self-healing test: the teaching assistant picks the Pod.
- Push to GitHub when we finish (commands in `docs/team-deploy-guide.md` section 4). Do not commit real passwords.

---

## Quick troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| App Pod `0/1 Ready`, logs say "Database not reachable" | Wrong `DB_HOST`, firewall, or `pg_hba` rule. Re-run the `pgtest` step. |
| `ErrImageNeverPull` | `minikube image load login-monitor:latest` |
| `docker: permission denied` | `sudo usermod -aG docker $USER && newgrp docker` |
| Port 8000 already in use | `sudo systemctl stop login-monitor` or stop the other container |
| Nginx shows the default page | `sudo rm -f /etc/nginx/sites-enabled/default && sudo systemctl reload nginx` |
| minikube cannot start (memory) | Give the VM at least 4 GB RAM, or `--memory=1800mb` with 2 CPUs; stop other services first |
