#!/usr/bin/env bash
# usage: scripts/measure.sh k8s|hybrid   (3 timed runs, prints the average)
cd "$(dirname "$0")/.."
MODE="$1"
case "$MODE" in
  k8s) DIR=k8s/stage3;;
  hybrid) DIR=k8s/stage4;;
  *) echo "usage: $0 k8s|hybrid"; exit 1;;
esac
clean() {
  kubectl delete -f k8s/stage3/ --ignore-not-found >/dev/null 2>&1
  kubectl delete -f k8s/stage4/ --ignore-not-found >/dev/null 2>&1
  # a terminating Pod still reports Ready, so wait until every old Pod is really gone
  kubectl wait --for=delete pod --all --timeout=180s >/dev/null 2>&1
}
total=0
for i in 1 2 3; do
  clean
  S=$(date +%s.%N)
  kubectl apply -f "$DIR" >/dev/null
  [ "$MODE" = k8s ] && kubectl rollout status deployment/db --timeout=180s >/dev/null
  kubectl rollout status deployment/login-monitor --timeout=180s >/dev/null
  E=$(date +%s.%N)
  t=$(awk -v s="$S" -v e="$E" 'BEGIN{printf "%.2f", e-s}')
  echo "run $i: $t s   restarts: $(kubectl get pods -l app=login-monitor --no-headers | awk '{print $4}' | tr '\n' ' ')"
  total=$(awk -v a="$total" -v b="$t" 'BEGIN{print a+b}')
done
awk -v t="$total" 'BEGIN{printf "AVERAGE: %.2f s\n", t/3}'
