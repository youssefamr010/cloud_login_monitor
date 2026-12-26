# Project Proposal: Login Monitor, One Service, Four Ways

**Course:** CET322 Introduction to Cloud Computing | **Track:** D (Cybersecurity) | **Year:** 2026/2027
**Team:** Omar Rady, Youssef Amr, Mohamed Hany, Mohamed Abdelrazek, Mohamed Hatem, Anwer Nasr, Abdelrahman Saned

## 1. Problem
A login page is a common target for password guessing. Without a record of attempts, repeated failures against one account go unnoticed.

## 2. Proposed solution
A small web service with two components: a Flask web app and a PostgreSQL database. It records every login attempt (username, success, time) and lists accounts whose last five attempts all failed. It observes and flags only; it does not block anyone. Only demo credentials and synthetic data are used, on machines owned by the team.

## 3. Cloud focus
The application is deliberately small. The project's value is deploying the same service four ways and comparing them with our own measurements.

| Stage | Week | Model | Evidence |
|---|---|---|---|
| 1 | 10 | Virtual machine | Ubuntu on VirtualBox, gunicorn + systemd + Nginx, written install steps |
| 2 | 10 | Containers | Dockerfile, two containers on one network, named volume (done) |
| 3 | 11 | Kubernetes | minikube, 2 replicas, Service, self-healing, scale to 4 |
| 4 | 12 | Hybrid | Database on the VM, app Pods on Kubernetes |

## 4. Success criteria
- Five failed logins make the account appear under Suspicious accounts.
- Data survives restarts and Pod/container deletion in every model.
- A table of five measurements (start time, disk, idle memory, behaviour when the app stops, effort to run four copies) filled for all four models, with a short conclusion on when each model fits.

## 5. Risks and mitigations
| Risk | Mitigation |
|---|---|
| Pods cannot reach the VM database (Stage 4) | Bridged networking, test with `psql` first |
| Laptop resources too small for VM + minikube | Run stages one at a time, 2 GB RAM VM |
| Time pressure | Application kept minimal; extra features are non-goals |

## 6. Timeline
Week 9 proposal and repo; Week 10 Stages 1-2; Week 11 Stage 3; Week 12 Stage 4 and measurements; Week 13 report, README, backup video, demo; Week 14 remaining demos.

## 7. Tools
VirtualBox, Ubuntu Server, Nginx, Docker, minikube, kubectl, PostgreSQL 16, Python/Flask, Git/GitHub. All free.
