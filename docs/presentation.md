# Login Monitor: One Service, Four Ways
### Presentation Deck

**Course:** CET322 Introduction to Cloud Computing — Faculty of Engineering Technology, El Sewedy University of Technology  
**Track:** D (Cybersecurity) | **Academic Year:** 2026/2027  
**Team:** Omar Rady, Youssef Amr, Mohamed Hany, Mohamed Abdelrazek, Mohamed Hatem, Anwer Nasr, Abdelrahman Saned

---

## Slide 1 — Problem & Motivation

- Login pages are primary targets for **password-guessing (brute-force) attacks**.
- Without persistent logging of attempts, repeated failed logins against an account go unnoticed.
- **Goal:** Build the smallest useful security-monitoring service so team effort focuses on **cloud deployment, operation, resilience, and measurement**.

---

## Slide 2 — Proposed Solution & Scope

- **Two-component service:**
  1. **Flask Web App (`:8000`)** — Login form (`/`), Admin dashboard (`/admin`), Health probe (`/health`).
  2. **PostgreSQL 16 (`:5432`)** — Stores `(id, username, success, at)` in `attempts`.
- **Detection rule:** Flags any account whose **5 most recent attempts all failed** (SQL window query with `ROW_NUMBER()`).
- **Strict scope:** Observes and flags only (no blocking, no real user passwords, synthetic lab data only).

---

## Slide 3 — Application Architecture

```
Browser ──(HTTP :8000)──▶ Flask Web App ──(SQL :5432)──▶ PostgreSQL 16 ──▶ Persistent Volume
```

- Configuration via environment variables (`DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`).
- **Same application code** runs unchanged across all 4 deployment models.
- Startup retry loop (20 tries, 2s apart) removes startup-order dependencies between app and database.

---

## Slide 4 — Four Deployment Models (Overview)

| Stage | Model | Stack | Key Cloud Concept |
|---|---|---|---|
| **1** | Virtual Machine | Ubuntu Server + Nginx + Gunicorn/systemd + PostgreSQL | OS-level service management & reverse proxy |
| **2** | Containers | Docker (`loginnet` bridge + `pgdata` volume + 2 containers) | Isolation, DNS service discovery, persistent volumes |
| **3** | Kubernetes | minikube + 2 App Replicas + DB Deployment + PVC + NodePort | Declarative state, self-healing, horizontal scaling |
| **4** | Hybrid | PostgreSQL on VM + App Pods on Kubernetes (`DB_HOST=VM_IP`) | Stateful DB on dedicated VM + stateless scalable Pods |

---

## Slide 5 — Stage 1 & Stage 2 Deep Dive

- **Stage 1 (VM):**
  - Ubuntu Server on VirtualBox, PostgreSQL local, Gunicorn (`--preload -w 2`) managed by `systemd`, Nginx reverse proxy on port 80.
  - Survives VM reboots; manual scaling.
- **Stage 2 (Containers — Completed):**
  - `python:3.12-slim` image, `loginnet` bridge network, `pgdata` named volume.
  - Only the app publishes port `8000`; database stays internal.
  - Verified: data persists after `docker rm -f db app` and recreation.

---

## Slide 6 — Stage 3 & Stage 4 Deep Dive

- **Stage 3 (Kubernetes):**
  - 2 Flask replicas with `/health` `readinessProbe`, `NodePort 30080`, PostgreSQL backed by `PersistentVolumeClaim (1Gi)`.
  - Verified via Pod deletion (self-healing) and `kubectl scale --replicas=4`.
- **Stage 4 (Hybrid):**
  - Decouples state from compute: PostgreSQL stays on the VM while stateless Flask Pods run in minikube.
  - `ConfigMap` injects `DB_HOST=<VM_IP>`.

---

## Slide 7 — Comparison Measurements

| Measure | VM | Containers | Kubernetes | Hybrid |
|---|---|---|---|---|
| Time to start the service | **0.46 s** (avg of 3 runs) | **0.47 s** (avg of 3 runs) | *TBD* | *TBD* |
| Disk space used | **81 MB** app + DB (`34M` + `47M`) | **581.9 MB** (`533.5 MB` images + `48.2 MB` vol) | *TBD* | *TBD* |
| Memory used when idle | **2330 MiB** VM total (`free -m`) | **42.27 MiB** (`23.2` app + `19.07` db) | *TBD* | *TBD* |
| Behaviour when app stops | Stays down until `systemctl start` | Stays down until `docker start` | Auto-replaced by ReplicaSet | Auto-replaced by ReplicaSet |
| Effort to run 4 copies | High (4 ports/upstreams) | Medium (4 `docker run`) | 1 command (`kubectl scale`) | 1 command (`kubectl scale`) |

*(Fill exact measured averages from 3 runs per stage in `docs/measurements.md`.)*

---

## Slide 8 — Security, Risks & Conclusion

- **Security hygiene:** Lab-owned machines only, synthetic data only, placeholder credentials, no secrets in Git.
- **Key risks & mitigations:**
  - *Hybrid DB reachability:* Bridged networking + `psql` pre-check.
  - *Laptop RAM limits:* Run stages one at a time (2 GB VM).
- **Takeaway:** VMs give full OS control, Containers simplify packaging, Kubernetes automates self-healing & scaling, and Hybrid bridges stateful VMs with cloud-native compute.
