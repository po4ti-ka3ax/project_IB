#!/bin/sh
# Сборка стенда из сетевых пространств имён Linux (аналог отдельных ВМ)
set -eu
D=$(cd "$(dirname "$0")" && pwd); L=$(dirname "$D"); NL="python3 $D/nl.py"
inns(){ ns=$1; shift; nsenter --net=/run/netns/$ns "$@"; }
mkdir -p /run/netns
for ns in client fw web lansw ws intsrv; do touch /run/netns/$ns; unshare --net=/run/netns/$ns true; done

# Каналы: внешний сегмент, DMZ, внутренний сегмент (через коммутатор lansw)
$NL veth eth0 client ext0 fw
$NL veth eth0 web    dmz0 fw
$NL veth lan0 fw     p-fw lansw
$NL veth eth0 ws     p-ws lansw
$NL veth eth0 intsrv p-srv lansw
inns lansw $NL bridge br0
for p in p-fw p-ws p-srv; do inns lansw $NL master $p br0; inns lansw $NL up $p; done
inns lansw $NL up br0

cfg(){ ns=$1 dev=$2 cidr=$3 gw=${4:-}; inns $ns $NL up lo; inns $ns $NL addr $dev $cidr; inns $ns $NL up $dev; [ -n "$gw" ] && inns $ns $NL route $gw || true; }
cfg client eth0 203.0.113.10/24 203.0.113.1
cfg web    eth0 172.16.10.10/24 172.16.10.1
cfg ws     eth0 10.10.10.20/24  10.10.10.1
cfg intsrv eth0 10.10.10.30/24  10.10.10.1
cfg fw ext0 203.0.113.1/24; inns fw $NL addr dmz0 172.16.10.1/24; inns fw $NL up dmz0
inns fw $NL addr lan0 10.10.10.1/24; inns fw $NL up lan0
inns fw sh -c 'echo 1 > /proc/sys/net/ipv4/ip_forward'

# Журнал nftables из непривилегированных netns попадает в журнал ядра
echo 1 > /proc/sys/net/netfilter/nf_log_all_netns
inns fw nft -f "$L/firewall/nftables.conf"

# Службы: портал в DMZ (443 + 80) и учебный сервис во внутренней сети (8080)
inns web    sh -c "nohup python3 $D/web_server.py $D/www $L/pki/out/portal.crt $L/pki/out/portal.key >/tmp/web.log 2>&1 &"
mkdir -p /tmp/intsrv && echo "internal service OK" > /tmp/intsrv/index.html
inns intsrv sh -c "nohup python3 -m http.server 8080 --directory /tmp/intsrv >/tmp/intsrv.log 2>&1 &"
sleep 1; echo "Стенд поднят"
