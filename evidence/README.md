# Evidence folder

Put every screenshot here (in the matching stage folder) with the ID in the file name, e.g. `S05_stage1_admin-flagged.png`. Text output saved by `scripts/collect-evidence.sh` lands here automatically. Never include real passwords or personal data in a screenshot (the demo values are fine).

Status column: tick when the file is in the folder and was sent to Claude for the report.

| ID | Stage | What the screenshot must show | Done |
|---|---|---|---|
| S01 | 1 | VirtualBox manager with the VM and its settings (CPU, RAM, network) | [ ] |
| S02 | 1 | VM: `lsb_release -a` (Ubuntu) and `ip -brief a` (VM_IP) | [ ] |
| S03 | 1 | `systemctl status login-monitor` and `nginx` both active | [ ] |
| S04 | 1 | Host browser: login page at `http://VM_IP/` | [ ] |
| S05 | 1 | Host browser: `/admin` with a flagged account | [ ] |
| S06 | 1 | `/admin` after `sudo reboot` (data survives) | [ ] |
| S07 | 1 | `scripts/verify.sh` output (PASS, PASS) | [ ] |
| S08 | 2 | `docker build` end + `docker ps` with `app` and `db` | [ ] |
| S09 | 2 | `docker network inspect loginnet` (both containers) + `docker volume ls` | [ ] |
| S10 | 2 | Browser `/admin` with a flagged account | [ ] |
| S11 | 2 | `/admin` after `docker rm -f db app` and recreate (data survives) | [ ] |
| S12 | 3 | `minikube status` + `kubectl get nodes` | [ ] |
| S13 | 3 | `kubectl get deploy,pods,svc,pvc -o wide` (2 replicas Running) | [ ] |
| S14 | 3 | Self-healing: `kubectl get pods -w` while a Pod is deleted | [ ] |
| S15 | 3 | Scaling to 4: `kubectl scale ...` + `kubectl get pods` | [ ] |
| S16 | 3 | Service URL working (browser or `verify.sh` PASS) | [ ] |
| S17 | 4 | `pgtest` Pod reaching the VM database (count result) | [ ] |
| S18 | 4 | `kubectl get pods,svc` + `DB_HOST` equals VM_IP | [ ] |
| S19 | 4 | Browser `/admin` through the Kubernetes Service | [ ] |
| S20 | 4 | After `kubectl delete pods -l app=login-monitor`: new Pods Running, data still listed | [ ] |
| S21 | 4 | On the VM: `psql` query showing the same rows | [ ] |
| M01+ | Table 7 | Output of each measurement (note which cell) | [ ] |
| T01 | Team | GitHub commit history / contributors page | [ ] |
