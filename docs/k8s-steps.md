# Stages 3 and 4: Kubernetes and Hybrid (step by step)

Run on a machine you own. Needs Docker, minikube and kubectl.

## Stage 3: Kubernetes (database and app inside the cluster)
```bash
docker build -t login-monitor ./login-monitor
minikube start --driver=docker --memory=1800mb
minikube addons enable metrics-server
minikube image load login-monitor:latest
minikube image load postgres:16
time bash -c 'kubectl apply -f k8s/stage3/ && kubectl wait --for=condition=ready pod -l app=db --timeout=120s && kubectl wait --for=condition=ready pod -l app=login-monitor --timeout=120s'
kubectl get pods -w                      # confirm db and both app Pods are Ready
minikube service login-monitor --url     # open this URL, then /admin
```
Checks:
1. Self-healing: `kubectl delete pod <one-app-pod>`, then `kubectl get pods` shows a new Pod.
2. Scaling: `kubectl scale deployment login-monitor --replicas=4`.
3. Persistence: `kubectl delete pod -l app=db`, then open `/admin`. Data is still there (PVC `pgdata`).

## Stage 4: Hybrid (database on the VM, app on Kubernetes)
1. On the VM, do the "Stage 4 preparation" section of `docs/vm-install.md`.
2. Remove the in-cluster pieces: `kubectl delete -f k8s/stage3/`.
3. Edit `k8s/stage4/app.yaml`: replace `REPLACE_WITH_VM_IP` with the VM IP.
4. From the minikube host, confirm the VM answers: `psql -h VM_IP -U postgres -d loginmonitor`.
5. `kubectl apply -f k8s/stage4/` then `kubectl get pods`.
6. Open `minikube service login-monitor --url`, submit attempts, open `/admin`.
7. Check: `kubectl delete pods -l app=login-monitor`. When the new Pods are Ready, the data is still listed because it lives on the VM.

Note: the VM must be reachable from the minikube node (bridged network). If Pods stay `0/1 Ready`, the database is unreachable: check `kubectl logs <pod>` and the VM firewall.
