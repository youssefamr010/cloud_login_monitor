# D6 Backup video: about 3 minutes, screen recording

Record with OBS Studio (free) or the Windows Game Bar. Voice-over is optional; on-screen terminal is enough. Show the model name on screen at the start of each part.

| Time | Show | Say / prove |
|---|---|---|
| 0:00-0:15 | README top + architecture diagram | Login Monitor: app + PostgreSQL, deployed four ways |
| 0:15-0:45 | **VM**: browser `http://VM_IP/`, 5 wrong logins, `/admin` flagged; `systemctl status login-monitor nginx` | Nginx in front, gunicorn under systemd, DB on the same VM |
| 0:45-1:15 | **Containers**: `docker ps`, `docker network inspect loginnet`, `docker rm -f db app`, recreate, `/admin` still has data | Two containers, one network, data in volume `pgdata` |
| 1:15-2:00 | **Kubernetes**: `kubectl get pods`, delete one Pod (replaced), `kubectl scale deployment login-monitor --replicas=4` | Self-healing and scaling with one command |
| 2:00-2:40 | **Hybrid**: `kubectl get configmap ... DB_HOST`, `kubectl delete pods -l app=login-monitor`, `/admin` still shows data, VM `psql` same rows | DB on the VM (stateful), app on Kubernetes (stateless) |
| 2:40-3:00 | Table 7 (comparison) | One-sentence conclusion per model |
