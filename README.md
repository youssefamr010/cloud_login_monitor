# Login Monitor: One Service, Four Ways

**Course:** CET322 Introduction to Cloud Computing, Faculty of Engineering Technology, El Sewedy University of Technology
**Track:** D (Cybersecurity)
**Academic year:** 2026/2027

A small web service that records every login attempt made against our own application and flags accounts with repeated failed logins, so an administrator can see when someone is trying to guess a password. The same service is deployed in four ways (virtual machine, containers, Kubernetes, hybrid) and the four deployments are compared using measurements taken by the team.

> The application is the means of the project, not its purpose. It is kept deliberately small so that the effort goes into deployment, operation and measurement.

---

## 1. Team

| # | Name |
|---|------|
| 1 | Omar Rady |
| 2 | Youssef Amr |
| 3 | Mohamed Hany |
| 4 | Mohamed Abdelrazek |
| 5 | Mohamed Hatem |
| 6 | Anwer Nasr |
| 7 | Abdelrahman Saned |

Individual contributions are listed in the contribution statement (D7).

---

## 2. Problem and Users

**Problem.** A login page is a common target for password guessing. Without a record of attempts, nobody notices repeated failures against the same account.

**Users.**
- **End user:** signs in through the login page.
- **Administrator:** opens the admin page to review recent attempts and see which accounts look suspicious.

**Smallest useful version.** One login page that records each attempt, and one admin page that lists recent attempts and flags any account whose last five attempts all failed.

---

## 3. Goals and Non-Goals

### Goals
- Record every login attempt (username, success or failure, timestamp).
- Flag any account with 5 consecutive failed attempts.
- Run the same two-component service as a VM, as containers, on Kubernetes, and as a hybrid.
- Keep data across restarts and Pod or container deletion.
- Measure and compare the four deployments.

### Non-Goals
- Real authentication, user registration or password storage.
- Blocking or rate limiting attackers (the service only observes and flags).
- Extra application features (they carry no marks in this project).

---

## 4. Architecture

The service has two components that communicate:

1. **Web application** (Python, Flask) on port 8000.
2. **Database** (PostgreSQL 16) on port 5432.

```mermaid
flowchart LR
    U[User / Admin browser] -->|HTTP :8000| A[Web app<br/>Flask]
    A -->|SQL :5432| D[(PostgreSQL<br/>attempts table)]
    D --- V[(Volume: pgdata)]
```

### Request flow

1. The browser sends `POST /` with a username and password.
2. The app checks the demo credentials, then inserts one row into `attempts` (username, success, time).
3. The admin opens `GET /admin`. The app runs one query to find flagged accounts and one query for the latest 50 attempts, then renders both.

---

## 5. Components

### 5.1 Web application (`app.py`)

| Route | Method | Purpose |
|-------|--------|---------|
| `/` | GET | Show the login form |
| `/` | POST | Record the attempt and show the result message |
| `/admin` | GET | Show flagged accounts and the latest 50 attempts |

- The app reads its database settings from environment variables, so the same code runs unchanged in every deployment model.
- At start-up the app retries the database connection (20 tries, 2 seconds apart) and creates the table if it does not exist. This removes any dependency on start order.
- Only demo credentials are used (`demo` / `demo123`). No real passwords or keys are stored in the repository.

| Variable | Default | Meaning |
|----------|---------|---------|
| `DB_HOST` | `db` | Database host name or IP address |
| `DB_NAME` | `loginmonitor` | Database name |
| `DB_USER` | `postgres` | Database user |
| `DB_PASSWORD` | `postgres` | Database password (course demo value only) |

### 5.2 Database (PostgreSQL 16)

Single table:

```sql
CREATE TABLE IF NOT EXISTS attempts (
    id        SERIAL PRIMARY KEY,
    username  TEXT,
    success   BOOLEAN,
    at        TIMESTAMP DEFAULT NOW()
);
```

### 5.3 Flagging rule

An account is flagged as suspicious when its **five most recent attempts are all failures**. The query numbers each account's attempts from newest to oldest, keeps the first five, and flags the account if it has exactly five and none of them succeeded.

An empty username is treated as an account name like any other, so repeated empty submissions are also flagged.

---

## 6. Deployment Models

The same service is deployed four ways.

| Stage | Week | Model | What it shows |
|-------|------|-------|---------------|
| 1 | 10 | Virtual machine | Ubuntu on VirtualBox, app served through Nginx, installation steps written down |
| 2 | 10 | Containers | Dockerfile, two containers on one network, data in a volume |
| 3 | 11 | Kubernetes | minikube, Deployment with two replicas, Service, self-healing, scaling |
| 4 | 12 | Hybrid | Database on the VM, application in containers on Kubernetes |

### Stage 2: Containers (completed)

#### Design

```mermaid
flowchart TB
    subgraph H[Docker host]
        subgraph N[Docker network: loginnet]
            A[container: app<br/>image login-monitor<br/>port 8000]
            D[container: db<br/>image postgres:16]
        end
        V[(volume: pgdata)]
        D --- V
    end
    B[Browser] -->|localhost:8000| A
    A -->|host name db :5432| D
```

| Decision | Reason |
|----------|--------|
| Separate database container | Two components that communicate, as required |
| User-defined network `loginnet` | Containers find each other by name, so the app connects to the host name `db` |
| Named volume `pgdata` | Data lives outside the container, so it survives restart and removal |
| Only the app publishes a port | The database is reachable only from inside the network |
| `python:3.12-slim` base image | Small image and fast build |

#### Files

| File | Purpose |
|------|---------|
| `login-monitor/app.py` | The Flask application (also exposes `/health` for probes) |
| `login-monitor/requirements.txt` | Python dependencies (`flask`, `psycopg2-binary`) |
| `login-monitor/Dockerfile` | Builds the application image |

#### Run it

```bash
# 1. Network and volume
docker network create loginnet
docker volume create pgdata

# 2. Database container
docker run -d --name db --network loginnet \
  -v pgdata:/var/lib/postgresql/data \
  -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=loginmonitor \
  postgres:16

# 3. Build the application image
docker build -t login-monitor ./login-monitor

# 4. Application container
docker run -d --name app --network loginnet -p 8000:8000 login-monitor
```

Open `http://localhost:8000`. The admin page is at `http://localhost:8000/admin`.

#### Verify

1. Submit a wrong username five times in a row (for example `test`).
2. Open `/admin`. The account appears under **Suspicious accounts**.
3. Restart the containers:
   ```bash
   docker restart db
   sleep 5
   docker restart app
   ```
4. Open `/admin` again. The attempts are still listed.
5. Stronger test: remove and recreate both containers.
   ```bash
   docker rm -f db app
   docker run -d --name db --network loginnet -v pgdata:/var/lib/postgresql/data \
     -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=loginmonitor postgres:16
   sleep 10
   docker run -d --name app --network loginnet -p 8000:8000 login-monitor
   ```
   The data is still present, because it lives in the `pgdata` volume and not in the container.

#### Clean up

```bash
docker rm -f app db
docker network rm loginnet
docker volume rm pgdata     # this deletes the stored data
```

### Stage 1: Virtual machine (completed)

The app is installed on the VM with gunicorn under systemd and served through Nginx, with PostgreSQL on the same VM. Steps: [`docs/vm-install.md`](docs/vm-install.md). Config files are in `deploy/`.

### Stage 3: Kubernetes

minikube cluster, Deployment with two replicas and a Service, a deleted Pod is replaced, scaling from two to four replicas with one command. YAML files are in `k8s/stage3/` (database and app). Full steps: [`docs/k8s-steps.md`](docs/k8s-steps.md).

```bash
minikube start
minikube image load login-monitor:latest
kubectl apply -f k8s/stage3/
kubectl get pods
kubectl delete pod <one-app-pod>        # self-healing
kubectl scale deployment login-monitor --replicas=4
minikube service login-monitor --url
```

### Stage 4: Hybrid

Steps: [`docs/k8s-steps.md`](docs/k8s-steps.md). Manifest: `k8s/stage4/app.yaml` (set `DB_HOST` in the ConfigMap to the VM's IP). Design:

```mermaid
flowchart LR
    B[Browser] --> S[Kubernetes Service]
    subgraph K[Kubernetes cluster: minikube]
        S --> P1[Pod: app]
        S --> P2[Pod: app]
    end
    P1 -->|VM IP :5432| DB[(PostgreSQL on the VM)]
    P2 -->|VM IP :5432| DB
```

| Component | Placed on | Why |
|-----------|-----------|-----|
| Database | Virtual machine | Stateful and long-lived, so a dedicated machine suits it |
| Application | Containers on Kubernetes | Stateless, so it can be replicated, replaced and scaled |

The application image from Stage 2 is reused. The database address is passed through `DB_HOST`. The check is that data remains after the application Pods are deleted.

---

## 7. Failure Behaviour and Persistence

| Event | Result |
|-------|--------|
| App container restarts | Service returns, data intact |
| Database container restarts | App reconnects on the next request, data intact |
| Either container removed and recreated | Data intact, because it is stored in the `pgdata` volume |
| Volume removed | Data lost (expected) |
| App starts before the database is ready | App retries the connection for about 40 seconds |

---

## 8. Security Considerations

- The service is run only on machines owned and operated by the team. No scanning or attacking of other networks.
- Only synthetic data. No real personal records.
- The demo credentials and database password are placeholders for the course. They must not be reused anywhere else.
- Real passwords and keys are never committed to this repository.
- The service only records and flags. It does not block attackers.

---

## 9. Measurements

All four columns were measured by the team on one Kali Linux VM (VMware Workstation, 4 CPU, 3.9 GB RAM). How each cell was measured: [`docs/measurements.md`](docs/measurements.md). Step-by-step manual runbook: [`docs/RUNBOOK.md`](docs/RUNBOOK.md). Status against the course document: [`docs/STATUS.md`](docs/STATUS.md). Project proposal: [`docs/proposal.md`](docs/proposal.md). Team quick-start guide: [`docs/team-deploy-guide.md`](docs/team-deploy-guide.md). Presentation slides: [`docs/presentation.md`](docs/presentation.md) (or open [`docs/presentation.html`](docs/presentation.html) in a browser).

| Measure | VM | Containers | Kubernetes | Hybrid |
|---------|----|------------|------------|--------|
| Time to start the service | 0.46 s (avg of 0.42 s, 0.46 s, 0.51 s) | 0.47 s (avg of 0.43 s, 0.47 s, 0.51 s) | 25.89 s (avg of 25.73 s, 26.02 s, 25.92 s; includes starting PostgreSQL in the cluster) | 5.95 s (avg of 5.92 s, 5.92 s, 6.01 s; database already running on the VM) |
| Disk space used | 81 MB app + DB (`34M` `/opt/login-monitor`, `47M` `/var/lib/postgresql`) | 581.9 MB (`533.5 MB` images + `48.2 MB` `pgdata` volume) | about 3.5 GB (minikube node image `1.34 GB` + `1.6 GB` containerd + `563 MB` minikube, measured inside the node) | same cluster (about 3.5 GB) + `63 MB` PostgreSQL data on the VM |
| Memory used when idle | 216.0 MiB service processes (gunicorn + postgres + nginx, summed RSS); the whole guest OS uses 2330 MiB (`free -m`; 3879 MiB total) | 42.27 MiB (`23.2 MiB` app + `19.07 MiB` db) | 67 MiB Pods (`22 MiB` db + `23 MiB` + `22 MiB` app; excludes the minikube control plane) | about 133 MiB: `25 MiB` + `25 MiB` app Pods + `82.9 MiB` PostgreSQL on the VM (summed RSS) |
| Behaviour when the application is stopped | Stays down until `systemctl start` (Nginx returns 502) | Stays down until `docker start app` (connection refused) | A deleted Pod is replaced in about 6 s and the Service keeps answering; only scaling to 0 leaves it down | App Pods replaced the same way. If the VM database stops, the Pods become `0/1 Ready` and `/health` returns 503 until PostgreSQL returns, then they recover with 0 restarts |
| Effort to run four copies of the application | High (4 units/ports + Nginx upstream config) | Medium (4 `docker run` commands on different ports) | Low: one command, `kubectl scale deployment login-monitor --replicas=4` | Low: the same one command; all copies share the one database on the VM |

Notes: the VM and Kubernetes memory figures are not like-for-like with the container figure (the VM column counts the Nginx and gunicorn processes and shared pages; the Kubernetes column excludes the minikube control plane). Start-time for Kubernetes includes starting PostgreSQL, which the hybrid does not.

## 10. Repository Layout

```
login-monitor/                 # repository root
├── login-monitor/             # the application
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── README.md
├── docs/                      # STATUS, RUNBOOK, proposal, presentation, team-deploy-guide, vm-install, k8s-steps, measurements, contributions, video-script
├── evidence/                  # screenshots and saved command output, one folder per stage (see evidence/README.md)
├── deploy/                    # systemd unit and Nginx config for the VM
├── k8s/                       # stage3/ (db + app) and stage4/ (hybrid app)
└── scripts/                   # verify.sh, measure.sh, collect-evidence.sh
```

---

## 11. Timeline

| Week | Work | Checkpoint |
|------|------|------------|
| 9 | Team, track, proposal, repository | Proposal approved |
| 10 | Stage 1 (VM) and Stage 2 (containers) | Checkpoint 1 |
| 11 | Stage 3 (Kubernetes) | Checkpoint 2 |
| 12 | Stage 4 (hybrid), measurements | Checkpoint 3 |
| 13 | Report, README, backup video, demonstration | Deliverables submitted |
| 14 | Remaining demonstrations | |

---

## 12. Tools

VirtualBox with Ubuntu Server, Nginx, Docker, minikube and kubectl, PostgreSQL, Python and Flask, Git and GitHub, Visual Studio Code. All are free of charge.
