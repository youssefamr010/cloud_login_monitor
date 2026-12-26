#!/usr/bin/env bash
# Saves the output of the key commands for one stage into evidence/<stage>/ as text files.
# Usage: scripts/collect-evidence.sh stage1|stage2|stage3|stage4
# Text evidence supports (but does not replace) the screenshots.
set -u
STAGE="${1:-}"
cd "$(dirname "$0")/.."
ts() { date '+%Y-%m-%d_%H-%M-%S'; }
run() {  # run <outdir> <name> <command...>
  local dir="$1" name="$2"; shift 2
  mkdir -p "$dir"
  { echo "# $(date '+%F %T')  \$ $*"; "$@" 2>&1; } | tee "$dir/$(ts)_$name.txt"
}
sh() { bash -c "$*"; }
case "$STAGE" in
  stage1)
    D=evidence/stage1-vm
    run $D os            sh 'lsb_release -a; uname -a; ip -brief a'
    run $D services      sh 'systemctl is-active login-monitor nginx postgresql; systemctl status login-monitor --no-pager | head -15'
    run $D nginx-test    sh 'nginx -t; curl -sI http://127.0.0.1/ | head -5'
    run $D verify        scripts/verify.sh http://127.0.0.1
    ;;
  stage2)
    D=evidence/stage2-containers
    run $D containers    docker ps
    run $D network       sh 'docker network inspect loginnet --format "{{range .Containers}}{{.Name}} {{.IPv4Address}}{{println}}{{end}}"'
    run $D volume        sh 'docker volume ls | grep pgdata; docker volume inspect pgdata --format "{{.Mountpoint}}"'
    run $D images        docker images
    run $D verify        scripts/verify.sh http://127.0.0.1:8000
    ;;
  stage3)
    D=evidence/stage3-kubernetes
    run $D cluster       sh 'minikube status; kubectl get nodes -o wide'
    run $D resources     sh 'kubectl get deploy,pods,svc,pvc -o wide'
    run $D verify        scripts/verify.sh "$(minikube service login-monitor --url | head -1)"
    ;;
  stage4)
    D=evidence/stage4-hybrid
    run $D config        sh 'kubectl get configmap login-monitor-config -o yaml | grep DB_HOST'
    run $D resources     sh 'kubectl get deploy,pods,svc -o wide'
    run $D verify        scripts/verify.sh "$(minikube service login-monitor --url | head -1)"
    ;;
  *) echo "Usage: $0 stage1|stage2|stage3|stage4"; exit 1 ;;
esac
echo; echo "Saved under evidence/. Now take your screenshots too (see evidence/README.md)."
