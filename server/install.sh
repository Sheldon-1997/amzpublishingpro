#!/usr/bin/env bash
# Installs the inquiry mail sender for amzpublishingpro.com on a Linux server.
#
#   sudo bash install.sh inspect     Read-only report about the server. Changes nothing.
#   sudo bash install.sh install     Installs or updates the mail sender. Asks for the mailbox password.
#   sudo bash install.sh web         Publishes it at https://api.amzpublishingpro.com through nginx.
#   sudo bash install.sh test        Sends one test email to the business inbox.
#   sudo bash install.sh status      Shows whether it is running and what is waiting.
#   sudo bash install.sh uninstall   Removes the program. Saved inquiries are kept.
#
# The mailbox password is typed on the server, hidden, and stored only in
# /etc/amz-mailer/password (readable by root and the service account).
# It is never printed, logged, or sent anywhere except the mail server.
set -euo pipefail

DOMAIN="${DOMAIN:-api.amzpublishingpro.com}"
MAILBOX="${MAILBOX:-info@amzpublishingpro.com}"
PORT="${PORT:-8787}"
REF="${REF:-main}"
SOURCE_URL="https://raw.githubusercontent.com/Sheldon-1997/amzpublishingpro/${REF}/server/amz_mailer.py"

APP_DIR=/opt/amz-mailer
DATA_DIR=/var/lib/amz-mailer
CONF_DIR=/etc/amz-mailer
SERVICE_USER=amzmailer
UNIT=/etc/systemd/system/amz-mailer.service
ACME_ROOT=/var/www/amz-mailer-acme
HERE="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || echo /nonexistent)"

say() { printf '\n== %s\n' "$*"; }
fail() { printf '\nSTOPPED: %s\n' "$*" >&2; exit 1; }
need_root() { [ "$(id -u)" -eq 0 ] || fail "Run this with sudo or as root."; }
have() { command -v "$1" >/dev/null 2>&1; }

inspect() {
  say "System"
  ( . /etc/os-release 2>/dev/null && echo "${PRETTY_NAME:-unknown}" ) || echo "unknown system"
  echo "kernel $(uname -r), $(nproc 2>/dev/null || echo '?') CPU"
  free -m 2>/dev/null | awk 'NR==2 {print "memory: " $2 " MB total, " $7 " MB available"}'
  df -h / 2>/dev/null | awk 'NR==2 {print "disk /: " $4 " free of " $2}'
  echo "python3: $(python3 --version 2>&1 || echo missing)"
  echo "systemd: $(systemctl --version 2>/dev/null | head -1 || echo missing)"

  say "Addresses"
  hostname -I 2>/dev/null || ip -4 -o addr show scope global 2>/dev/null | awk '{print $4}'

  say "Who listens on the web ports and on $PORT"
  (ss -ltnp 2>/dev/null || netstat -ltnp 2>/dev/null) | grep -E ":(80|443|${PORT})[[:space:]]" || echo "nothing"

  say "Web servers"
  for name in nginx apache2 httpd caddy lshttpd; do
    if have "$name" || systemctl list-unit-files 2>/dev/null | grep -q "^${name}\.service"; then
      echo "$name: $(systemctl is-active "$name" 2>/dev/null || echo not-a-service)"
    fi
  done
  have nginx && nginx -v 2>&1 | head -1
  [ -d /usr/local/cpanel ] && echo "control panel: cPanel/WHM"
  [ -d /usr/local/psa ] && echo "control panel: Plesk"
  if [ -d /etc/nginx ]; then
    echo "nginx includes: $(grep -hsE "^[[:space:]]*include[[:space:]].*(conf\.d|sites-enabled)" /etc/nginx/nginx.conf | tr -s ' ' | tr '\n' ' ')"
    for site in /etc/nginx/sites-enabled/* /etc/nginx/conf.d/*.conf; do
      [ -e "$site" ] || continue
      echo "site $(basename "$site"): $(grep -hsE "^[[:space:]]*(listen|server_name)[[:space:]]" "$site" | tr -s ' ' | sed 's/^ //' | sort -u | tr '\n' ' ')"
    done
  fi

  say "Certificates"
  if have certbot; then certbot --version 2>&1 | head -1; ls /etc/letsencrypt/live 2>/dev/null | grep -v README || true; else echo "certbot: not installed"; fi

  say "Firewall"
  if have ufw; then ufw status 2>/dev/null | head -20; fi
  if have firewall-cmd; then echo "firewalld: $(firewall-cmd --state 2>&1)"; firewall-cmd --list-services --list-ports 2>/dev/null || true; fi
  if ! have ufw && ! have firewall-cmd; then echo "no ufw or firewalld; iptables INPUT rules: $(iptables -S INPUT 2>/dev/null | wc -l)"; fi

  say "Can this server reach the mail server"
  python3 - <<'PY' || true
import socket
for host, port in (("smtpout.secureserver.net", 465), ("smtpout.secureserver.net", 587), ("smtp.titan.email", 465)):
    try:
        socket.create_connection((host, port), timeout=8).close()
        print("%s:%s reachable" % (host, port))
    except Exception as error:
        print("%s:%s NOT reachable (%s)" % (host, port, type(error).__name__))
PY

  say "Name $DOMAIN"
  getent hosts "$DOMAIN" || echo "does not resolve yet"

  say "Other mail and lead services already on this server (names only)"
  systemctl list-units --type=service --type=timer --all --no-legend --plain 2>/dev/null | awk '{print $1, $3, $4}' | grep -iE "lead|mail|notify|postfix|exim|gunicorn|uwsgi|daphne" || echo "none found by name"

  say "Files that still mention the old secureserver.net server name (names only)"
  grep -rIls --exclude-dir=venv --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=letsencrypt --exclude='*.log' --exclude='amz-*' \
    "secureserver\.net" /etc /srv /root /home /usr/local/bin /var/spool/cron 2>/dev/null | head -25 || true
  echo "this server calls itself: $(hostname -f 2>/dev/null || hostname)"

  say "Mail sender"
  if [ -f "$UNIT" ]; then echo "installed, $(systemctl is-active amz-mailer 2>/dev/null)"; else echo "not installed"; fi
  echo
  echo "Report finished. Nothing was changed."
}

fetch_program() {
  local target="$1"
  if [ -f "$HERE/amz_mailer.py" ]; then
    cp "$HERE/amz_mailer.py" "$target"
  else
    have curl || fail "curl is needed to download the program."
    curl -fsSL "$SOURCE_URL" -o "$target" || fail "Could not download the program from $SOURCE_URL"
  fi
  python3 -m py_compile "$target" || fail "The downloaded program is not valid Python."
}

run_as_service() {
  # Runs the program once with the service's own settings and account.
  local settings
  settings="$(grep -v '^#' "$CONF_DIR/env" | xargs)"
  # shellcheck disable=SC2086
  runuser -u "$SERVICE_USER" -- env -i PATH=/usr/bin:/bin $settings "$(command -v python3)" "$APP_DIR/amz_mailer.py" "$@"
}

install_service() {
  need_root
  have python3 || fail "Python 3 is not installed."
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 6) else 1)' || fail "Python 3.6 or newer is needed."
  have systemctl || fail "This server does not use systemd."
  if (ss -ltn 2>/dev/null || true) | grep -qE "127\.0\.0\.1:${PORT}[[:space:]]" && ! systemctl is-active --quiet amz-mailer; then
    fail "Port $PORT is already used by something else. Run again with PORT=another-number."
  fi

  say "Account and folders"
  id "$SERVICE_USER" >/dev/null 2>&1 || useradd --system --home-dir "$DATA_DIR" --shell "$(command -v nologin || echo /bin/false)" "$SERVICE_USER"
  install -d -m 0755 "$APP_DIR"
  install -d -m 0750 -o root -g "$SERVICE_USER" "$CONF_DIR"
  install -d -m 0700 -o "$SERVICE_USER" -g "$SERVICE_USER" "$DATA_DIR"

  say "Program"
  local staged
  staged="$(mktemp)"
  fetch_program "$staged"
  install -m 0644 "$staged" "$APP_DIR/amz_mailer.py"
  rm -f "$staged"

  say "Mailbox password"
  if [ ! -s "$CONF_DIR/password" ] || [ "${1:-}" = "--new-password" ]; then
    local first second
    echo "Type the password of $MAILBOX. Nothing appears while you type."
    read -r -s -p "Password: " first </dev/tty; echo
    read -r -s -p "Once more: " second </dev/tty; echo
    [ -n "$first" ] || fail "No password was typed."
    [ "$first" = "$second" ] || fail "The two entries were different. Run the command again."
    ( umask 077; printf '%s' "$first" > "$CONF_DIR/password" )
    unset first second
  else
    echo "A password is already stored. To replace it: sudo bash install.sh install --new-password"
  fi
  chown root:"$SERVICE_USER" "$CONF_DIR/password"
  chmod 0640 "$CONF_DIR/password"

  say "Finding the mail server that accepts this mailbox"
  local found=""
  for candidate in "smtpout.secureserver.net 465" "smtp.titan.email 465" "smtpout.secureserver.net 587"; do
    set -- $candidate
    cat > "$CONF_DIR/env" <<EOF
# Settings for the inquiry mail sender. No password in this file.
MAILER_BIND=127.0.0.1
MAILER_PORT=$PORT
ALLOWED_ORIGINS=https://amzpublishingpro.com,https://www.amzpublishingpro.com
SMTP_HOST=$1
SMTP_PORT=$2
SMTP_USER=$MAILBOX
SMTP_PASS_FILE=$CONF_DIR/password
MAIL_TO=$MAILBOX
DATA_DIR=$DATA_DIR
EOF
    chown root:"$SERVICE_USER" "$CONF_DIR/env"; chmod 0640 "$CONF_DIR/env"
    if run_as_service check; then found="$1:$2"; break; else echo "  $1:$2 did not accept the sign-in"; fi
  done
  [ -n "$found" ] || fail "No mail server accepted the mailbox sign-in. Check the password, then run: sudo bash install.sh install --new-password"

  say "Service"
  cat > "$UNIT" <<EOF
[Unit]
Description=AMZ Publishing Pro inquiry mail sender
After=network-online.target
Wants=network-online.target

[Service]
User=$SERVICE_USER
Group=$SERVICE_USER
EnvironmentFile=$CONF_DIR/env
ExecStart=$(command -v python3) $APP_DIR/amz_mailer.py
Restart=always
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=$DATA_DIR
ProtectKernelTunables=true
ProtectControlGroups=true
RestrictAddressFamilies=AF_INET AF_INET6
MemoryMax=128M

[Install]
WantedBy=multi-user.target
EOF
  systemctl daemon-reload
  systemctl enable amz-mailer >/dev/null 2>&1
  systemctl restart amz-mailer
  sleep 2
  systemctl is-active --quiet amz-mailer || { journalctl -u amz-mailer -n 15 --no-pager; fail "The service did not start."; }
  python3 - <<PY || fail "The service is running but does not answer on port $PORT."
import json, urllib.request
print("health:", json.load(urllib.request.urlopen("http://127.0.0.1:$PORT/health", timeout=5)))
PY
  echo
  echo "Installed. Mail goes out through $found as $MAILBOX."
  echo "Next: sudo bash install.sh test   then   sudo bash install.sh web"
}

nginx_conf_path() {
  if [ -d /etc/nginx/conf.d ] && grep -qs "conf.d/\*.conf" /etc/nginx/nginx.conf; then
    echo /etc/nginx/conf.d/amz-mailer.conf
  elif [ -d /etc/nginx/sites-enabled ]; then
    echo /etc/nginx/sites-enabled/amz-mailer.conf
  else
    return 1
  fi
}

write_nginx() {
  # $1 = conf path, $2 = "http" or "https"
  {
    cat <<EOF
# Inquiry mail sender for amzpublishingpro.com. Managed by install.sh.
server {
    listen 80;
    listen [::]:80;
    server_name $DOMAIN;
    location /.well-known/acme-challenge/ { root $ACME_ROOT; }
    location / { return 301 https://\$host\$request_uri; }
}
EOF
    if [ "$2" = "https" ]; then
      cat <<EOF

server {
    listen 443 ssl;
    listen [::]:443 ssl;
    server_name $DOMAIN;
    ssl_certificate /etc/letsencrypt/live/$DOMAIN/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/$DOMAIN/privkey.pem;
    client_max_body_size 64k;
    add_header Strict-Transport-Security "max-age=31536000" always;

    location = /inquiry {
        proxy_pass http://127.0.0.1:$PORT;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_read_timeout 60s;
    }
    location = /health { proxy_pass http://127.0.0.1:$PORT; }
    location / { return 404; }
}
EOF
    fi
  } > "$1"
}

apply_nginx() {
  # Never leaves nginx with a broken configuration: test first, undo on failure.
  local conf="$1" backup="$2"
  if nginx -t >/dev/null 2>&1; then
    systemctl reload nginx
  else
    nginx -t 2>&1 | tail -5
    if [ -n "$backup" ] && [ -f "$backup" ]; then mv "$backup" "$conf"; else rm -f "$conf"; fi
    fail "nginx refused the new site file, so it was removed. Nothing else was changed."
  fi
}

web() {
  need_root
  systemctl is-active --quiet amz-mailer || fail "Install the mail sender first: sudo bash install.sh install"
  have nginx && systemctl is-active --quiet nginx || fail "This step needs a running nginx. Run 'inspect' and share the report."
  local conf
  conf="$(nginx_conf_path)" || fail "Could not find where nginx keeps its site files."

  say "Name check"
  local resolved mine
  resolved="$(getent ahostsv4 "$DOMAIN" | awk '{print $1}' | sort -u | head -1 || true)"
  mine="$(hostname -I 2>/dev/null || true)"
  [ -n "$resolved" ] || fail "$DOMAIN does not resolve yet. Add the DNS record first."
  echo "$DOMAIN -> $resolved"
  case " $mine " in *" $resolved "*) echo "That is this server." ;; *) echo "WARNING: this server's own addresses are: $mine" ;; esac

  say "Site on port 80"
  install -d -m 0755 "$ACME_ROOT"
  local backup=""
  if [ -f "$conf" ]; then backup="$(mktemp)"; cp "$conf" "$backup"; fi
  if [ ! -f "/etc/letsencrypt/live/$DOMAIN/fullchain.pem" ]; then
    write_nginx "$conf" http
    apply_nginx "$conf" "$backup"

    say "Certificate"
    have certbot || fail "certbot is not installed. Install it (for example: apt-get install -y certbot, or dnf install -y certbot), then run this step again."
    # certbot asks for an email address and for agreement to the Let's Encrypt
    # terms the first time it is used on a server. Answer those on screen.
    certbot certonly --webroot -w "$ACME_ROOT" -d "$DOMAIN" </dev/tty || fail "The certificate was not issued. The site file stays on port 80 only."
  fi

  say "Site on port 443"
  [ -n "$backup" ] && [ -f "$backup" ] || { backup="$(mktemp)"; cp "$conf" "$backup"; }
  write_nginx "$conf" https
  apply_nginx "$conf" "$backup"
  rm -f "$backup"

  # Reload nginx whenever the certificate renews.
  install -d -m 0755 /etc/letsencrypt/renewal-hooks/deploy
  printf '#!/bin/sh\nsystemctl reload nginx\n' > /etc/letsencrypt/renewal-hooks/deploy/amz-mailer-reload.sh
  chmod 0755 /etc/letsencrypt/renewal-hooks/deploy/amz-mailer-reload.sh

  say "Check from outside"
  # nginx switches to the new site a moment after a reload, so try a few times.
  python3 - <<PY || fail "The address did not answer over https. Check that the firewall allows ports 80 and 443."
import json, sys, time, urllib.request
for attempt in range(8):
    time.sleep(2)
    try:
        print("https://$DOMAIN/health:", json.load(urllib.request.urlopen("https://$DOMAIN/health", timeout=15)))
        break
    except Exception as error:
        last = type(error).__name__
else:
    print("no answer:", last)
    sys.exit(1)
PY
  echo
  echo "Published at https://$DOMAIN/inquiry"
}

status() {
  need_root
  echo "service: $(systemctl is-active amz-mailer 2>/dev/null || true)"
  python3 - <<PY || true
import json, urllib.request
try:
    print("health:", json.load(urllib.request.urlopen("http://127.0.0.1:$PORT/health", timeout=5)))
except Exception as error:
    print("health: no answer (%s)" % type(error).__name__)
PY
  [ -f "$DATA_DIR/inquiries.jsonl" ] && echo "inquiries received: $(grep -c '"received"' "$DATA_DIR/inquiries.jsonl" || true)"
  echo "waiting to be sent: $(find "$DATA_DIR/pending" -name '*.json' 2>/dev/null | wc -l)"
  journalctl -u amz-mailer -n 12 --no-pager 2>/dev/null || true
}

uninstall() {
  need_root
  systemctl disable --now amz-mailer >/dev/null 2>&1 || true
  rm -f "$UNIT"; systemctl daemon-reload
  rm -rf "$APP_DIR"
  local conf
  if conf="$(nginx_conf_path 2>/dev/null)" && [ -f "$conf" ]; then
    rm -f "$conf"
    nginx -t >/dev/null 2>&1 && systemctl reload nginx
  fi
  rm -f /etc/letsencrypt/renewal-hooks/deploy/amz-mailer-reload.sh
  echo "Removed the program and its site file."
  echo "Kept: saved inquiries in $DATA_DIR and settings in $CONF_DIR. Delete those folders by hand if they are no longer needed."
}

REPORT=/root/amz-mailer-report.txt
case "${1:-}" in
  inspect)
    # The report is also saved, so it can be read a screen at a time:
    #   sed -n 1,38p /root/amz-mailer-report.txt
    if [ "$(id -u)" -eq 0 ]; then inspect 2>&1 | tee "$REPORT"; echo "saved to $REPORT ($(wc -l < "$REPORT") lines)"; else inspect; fi ;;
  install) shift; install_service "${1:-}" ;;
  web) web ;;
  test) need_root; run_as_service test ;;
  status) status ;;
  uninstall) uninstall ;;
  *) sed -n '2,13p' "$0" 2>/dev/null || true; exit 1 ;;
esac
