# Evidence log (terminal output captured by the team, 17-18 Dec 2026)

Environment: Kali Linux guest on VMware Workstation, 4 CPU, 3879 MiB RAM, VM IP 192.168.181.129 (eth0). Docker 28.5.2, minikube v1.39.0 (Kubernetes v1.37.0, driver docker), kubectl v1.38.0.
Screenshots are in `evidence/<stage>/`; this file holds the text of the key results.

## Stage 1: virtual machine
- `systemctl status login-monitor`: `active (running)`, gunicorn `--preload -w 2`, `curl -I http://127.0.0.1:8000` returned `HTTP/1.1 200 OK` (`Server: gunicorn`).
- After the Nginx step: `nginx -t` successful; `systemctl is-active nginx login-monitor postgresql` printed `active` three times; `curl -I http://127.0.0.1/` returned `HTTP/1.1 200 OK` with `Server: nginx`.
- Five failed logins for `test` and for `bruteforce_test` made both appear under Suspicious accounts (`/admin`, 13 FAILED rows).
- After a reboot: all three services `active`; `/admin` still listed all 13 attempts.

## Stage 2: containers
- `docker build -t login-monitor ./login-monitor` finished; image 144 MB; `docker ps`: `app` (0.0.0.0:8000->8000) and `db` (5432/tcp, not published).
- Network `loginnet`: `app 172.18.0.3/16`, `db 172.18.0.2/16`. Volume `pgdata` mounted at `/var/lib/postgresql/data`.
- `docker rm -f db app`, `docker ps -a` showed an empty table; both recreated with new container IDs; `curl .../admin | grep -o "23:57:29" | wc -l` printed `5`: the old attempts came back from the volume.

## Stage 3: Kubernetes
- 2 app replicas + 1 db Pod `1/1 Running`; Service `login-monitor` NodePort `8000:30080`; PVC `pgdata` Bound (1Gi).
- Self-healing: deleted `login-monitor-7ccb88c79-4hk2v`; `login-monitor-7ccb88c79-4p9tn` went Pending, ContainerCreating, Running (1/1) in 6 s; `/health` returned `ok` meanwhile.
- Scaling: `kubectl scale deployment login-monitor --replicas=4` gave 4 Running app Pods in 15 s.
- Persistence: `kubectl delete pod -l app=db`; replacement Pod Ready; `k8s_test` still flagged (data in the PVC).
- Problem found: first Pod restarted once: `psycopg2.errors.UniqueViolation ... attempts_id_seq already exists` (two replicas ran CREATE TABLE together). Fixed with `pg_advisory_xact_lock(42)`; later runs: 0 restarts.

## Stage 4: hybrid
- PostgreSQL made reachable from the cluster only: `listen_addresses='*'`, `pg_hba` rules for 192.168.49.0/24 and 172.17.0.0/16; `ss` showed `0.0.0.0:5432`.
- From inside the cluster: `kubectl run pgtest ... psql -h 192.168.181.129 ... select count(*) from attempts;` returned `13` (same as on the VM).
- `DB_HOST: 192.168.181.129`; 2 app Pods Running, no db Pod. `hybrid_test` rows were written to the VM database (`psql` on the VM showed them).
- All app Pods deleted; new Pods Ready; `bruteforce_test`, `hybrid_test` and `test` still flagged.
- Database stopped (`systemctl stop postgresql`): Pods `0/1 Ready`, `/health` 503; after start: `1/1`, `ok`, 0 restarts.

## Measurements (Table 7)
See the README, section 9, and `docs/measurements.md`.
