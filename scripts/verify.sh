#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-http://127.0.0.1:8000}"
TEST_USER="${2:-bruteforce_test}"

echo "[1/4] Checking /health at $BASE_URL/health ..."
curl -fsS "$BASE_URL/health"
echo ""

echo "[2/4] Sending 5 failed login attempts for user '$TEST_USER' ..."
for i in 1 2 3 4 5; do
  curl -fsS -X POST "$BASE_URL/" \
    -d "username=$TEST_USER" \
    -d "password=wrongpass_$i" >/dev/null
done

echo "[3/4] Checking /admin: '$TEST_USER' must be in the Suspicious accounts list ..."
# Only look at the part of the page before the "All attempts" table, so a user who
# merely appears in the history (but is not flagged) does not pass.
if curl -fsS "$BASE_URL/admin" | sed '/All attempts/,$d' | grep -q "<li>$TEST_USER</li>"; then
  echo "PASS: '$TEST_USER' is flagged as suspicious."
else
  echo "FAIL: '$TEST_USER' is not in the Suspicious accounts list."
  exit 1
fi

echo "[4/4] Sending 1 valid demo login ..."
curl -fsS -X POST "$BASE_URL/" -d "username=demo" -d "password=demo123" | grep -q "Welcome!"
echo "PASS: Demo login succeeded."
