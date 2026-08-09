#!/bin/sh
# Runs inside the `finance` zone container: provides the real sshd that the
# "mgmt-to-finance-admin-ssh" firewall rule is meant to gate (NET-22,
# management -> finance, administrative SSH, expect allow). Without this,
# the firewall rule is correct but there is nothing listening on tcp/22, so
# the control can never be exercised end-to-end.
set -eu
apk add --no-cache openssh-server >/dev/null 2>&1 || true
ssh-keygen -A >/dev/null 2>&1 || true
mkdir -p /var/run/sshd
/usr/sbin/sshd &
