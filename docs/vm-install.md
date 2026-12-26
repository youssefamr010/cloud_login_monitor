# Stage 1: Virtual machine installation steps

Goal: the app and database run on one Ubuntu/Debian-based VM, and the app opens in the host browser through Nginx.
Tested flow: Ubuntu Server (Kali/Debian use the same `apt` commands). Run everything on a machine you own.

## 1. Prepare the VM
1. Create the VM (2 CPU, 2 GB RAM, 20 GB disk). Use a network mode where the host can reach it (bridged, or host-only plus NAT).
2. Find its address: `ip a` (look for the `inet` line on the main interface). Call it `VM_IP`.

## 2. Install packages
```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip nginx postgresql git
```

## 3. Create the database
```bash
sudo systemctl enable --now postgresql
sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'postgres';"   # course demo value only
sudo -u postgres createdb loginmonitor
```

## 4. Get the code and install dependencies
```bash
sudo git clone https://github.com/OmarRady902/login-monitor /opt/login-monitor
sudo python3 -m venv /opt/login-monitor/venv
sudo /opt/login-monitor/venv/bin/pip install -r /opt/login-monitor/login-monitor/requirements.txt gunicorn
sudo chmod -R a+rX /opt/login-monitor
```

## 5. Run the app as a service
```bash
sudo cp /opt/login-monitor/deploy/login-monitor.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now login-monitor
sudo systemctl status login-monitor --no-pager
curl -I http://127.0.0.1:8000        # expect HTTP 200
```

## 6. Serve it through Nginx
```bash
sudo cp /opt/login-monitor/deploy/nginx-login-monitor.conf /etc/nginx/sites-available/login-monitor
sudo ln -sf /etc/nginx/sites-available/login-monitor /etc/nginx/sites-enabled/login-monitor
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl enable --now nginx && sudo systemctl reload nginx
sleep 1
```

## 7. Verify (from the host browser or `scripts/verify.sh`)
1. Run `/opt/login-monitor/scripts/verify.sh http://127.0.0.1` (or open `http://VM_IP/` and submit a wrong username five times).
2. Open `http://VM_IP/admin`. The username appears under Suspicious accounts.
3. Reboot the VM (`sudo reboot`), then open `/admin` again. The data is still there.

## Stage 4 preparation (database reachable from outside the VM)
```bash
PGCONF=$(sudo -u postgres psql -tAc "SHOW config_file;")
sudo sed -i "s/^#\?listen_addresses.*/listen_addresses = '*'/" "$PGCONF"
PGHBA=$(sudo -u postgres psql -tAc "SHOW hba_file;")
# allow only the minikube/Docker networks (not the whole internet):
for NET in 192.168.49.0/24 172.17.0.0/16; do sudo grep -q "$NET" "$PGHBA" || echo "host all all $NET scram-sha-256" | sudo tee -a "$PGHBA"; done
sudo systemctl restart postgresql
sudo ss -tlnp | grep 5432
```
From the other machine: `psql -h VM_IP -U postgres -d loginmonitor` should connect. The rule only allows the minikube (192.168.49.0/24) and Docker (172.17.0.0/16) networks; never open it to `0.0.0.0/0`.
