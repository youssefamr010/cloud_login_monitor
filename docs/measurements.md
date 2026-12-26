# Measurements (fill one column per deployment)

Run each measurement three times and record the average. Write the units next to every number.

| Measure | How to measure |
|---|---|
| Time to start the service | VM: `time sudo systemctl restart login-monitor` then `curl` until 200. Containers: `time docker start db app`. Kubernetes: time from `kubectl apply` until both Pods are Ready. Hybrid: same as Kubernetes. |
| Disk space used | VM: `df -h /` before and after install, or `du -sh /opt/login-monitor /var/lib/postgresql`. Containers: `docker system df`, `docker images`. Kubernetes: `minikube ssh -- df -h`. |
| Memory used when idle | VM: `free -m`. Containers: `docker stats --no-stream`. Kubernetes: `kubectl top pods` (needs `minikube addons enable metrics-server`). |
| Behaviour when the application is stopped | VM: `sudo systemctl stop login-monitor`, note that it stays down until restarted. Containers: `docker stop app`. Kubernetes: `kubectl delete pod <name>` and note it is replaced. |
| Effort to run four copies of the application | Count the commands and steps. VM: many. Containers: four `docker run` with different ports. Kubernetes: `kubectl scale deployment login-monitor --replicas=4`. |

## Results (average of three runs, units next to every number)

| Measure | VM | Containers | Kubernetes | Hybrid |
|---------|----|------------|------------|--------|
| Time to start the service | 0.46 s (avg of 0.42 s, 0.46 s, 0.51 s) | 0.47 s (avg of 0.43 s, 0.47 s, 0.51 s) | 25.89 s (avg of 25.73 s, 26.02 s, 25.92 s; includes starting PostgreSQL in the cluster) | 5.95 s (avg of 5.92 s, 5.92 s, 6.01 s; database already running on the VM) |
| Disk space used | 81 MB app + DB (`34M` `/opt/login-monitor`, `47M` `/var/lib/postgresql`) | 581.9 MB (`533.5 MB` images + `48.2 MB` `pgdata` volume) | about 3.5 GB (minikube node image `1.34 GB` + `1.6 GB` containerd + `563 MB` minikube, measured inside the node) | same cluster (about 3.5 GB) + `63 MB` PostgreSQL data on the VM |
| Memory used when idle | 216.0 MiB service processes (gunicorn + postgres + nginx, summed RSS); the whole guest OS uses 2330 MiB (`free -m`; 3879 MiB total) | 42.27 MiB (`23.2 MiB` app + `19.07 MiB` db) | 67 MiB Pods (`22 MiB` db + `23 MiB` + `22 MiB` app; excludes the minikube control plane) | about 133 MiB: `25 MiB` + `25 MiB` app Pods + `82.9 MiB` PostgreSQL on the VM (summed RSS) |
| Behaviour when the application is stopped | Stays down until `systemctl start` (Nginx returns 502) | Stays down until `docker start app` (connection refused) | A deleted Pod is replaced in about 6 s and the Service keeps answering; only scaling to 0 leaves it down | App Pods replaced the same way. If the VM database stops, the Pods become `0/1 Ready` and `/health` returns 503 until PostgreSQL returns, then they recover with 0 restarts |
| Effort to run four copies of the application | High (4 units/ports + Nginx upstream config) | Medium (4 `docker run` commands on different ports) | Low: one command, `kubectl scale deployment login-monitor --replicas=4` | Low: the same one command; all copies share the one database on the VM |

## Conclusion (when each model fits)

- **Virtual Machine:** best for a single, long-lived service that needs full control of the operating system and few copies (fast to start, 0.46 s, but every extra copy is manual work and a stopped service stays down).
- **Containers:** best for packaging and moving one application with its dependencies and for development or small deployments (0.47 s start, 42 MiB, data kept in a volume); restarting and scaling are still done by hand.
- **Kubernetes:** best when the service must stay available and scale: a deleted Pod was replaced in seconds and four copies need one command. The price is a much larger footprint (about 3.5 GB disk) and a slower first start (25.89 s with the database).
- **Hybrid:** best when the database is stateful and long-lived and the application is stateless: the app Pods start in 5.95 s, are replaced and scaled automatically, and the data survives Pod deletion because it lives on the VM. The database VM is a single point of failure: when PostgreSQL was stopped, the Pods stayed running but not ready (`/health` returned 503) until it returned.

Observation: the first Kubernetes run restarted one Pod because two replicas created the `attempts` table at the same moment on an empty database (`UniqueViolation`). A PostgreSQL advisory lock in `init_db()` fixed it, and all later runs had 0 restarts.

## Quick measurement commands for Stage 3 & Stage 4

Run each 3 times and record the average in the table above:

```bash
# Stage 3 start time
kubectl delete -f k8s/stage3/
time bash -c 'kubectl apply -f k8s/stage3/ && kubectl wait --for=condition=ready pod -l app=db --timeout=120s && kubectl wait --for=condition=ready pod -l app=login-monitor --timeout=120s'

# Stage 3 idle memory and disk
kubectl top pods
minikube ssh -- df -h /

# Stage 4 start time (after setting VM IP in k8s/stage4/app.yaml)
kubectl delete -f k8s/stage4/
time bash -c 'kubectl apply -f k8s/stage4/ && kubectl wait --for=condition=ready pod -l app=login-monitor --timeout=120s'
kubectl top pods
```
