#!/bin/sh
# Протокол проверок стенда. Запускать после up.sh.
D=$(cd "$(dirname "$0")" && pwd); L=$(dirname "$D")
SYS=/etc/ssl/certs/ca-certificates.crt
HOSTS=$D/client_hosts; printf '127.0.0.1 localhost\n172.16.10.10 portal.test\n' > $HOSTS
STORE=$D/client_trust_store.crt; cat $SYS $L/pki/out/ca.crt > $STORE   # хранилище клиента + корень учебного УЦ
E="env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=/root"

# run NS TRUST "команда": в своём netns, с /etc/hosts клиента и (если TRUST=yes) с корнем УЦ в хранилище
run(){ ns=$1 trust=$2; shift 2
  nsenter --net=/run/netns/$ns unshare -m sh -c "mount --bind $HOSTS /etc/hosts; \
    [ $trust = yes ] && mount --bind $STORE $SYS; $E sh -c '$*'" 2>&1; }
hdr(){ echo; echo "=== $1"; echo "время: $(date '+%F %T %Z')"; }
C='curl -sS --connect-timeout 3 -o /dev/null -w "HTTP %{http_code}, код проверки TLS=%{ssl_verify_result}\n"'

dmesg -C
hdr "П0a Учебный сервис доступен внутри LAN (рабочая станция -> 10.10.10.30:8080)"
run ws no "curl -sS --connect-timeout 3 http://10.10.10.30:8080/"
hdr "П0b Веб-сервер слушает 80 локально в DMZ"
run web no "curl -sS --connect-timeout 3 -o /dev/null -w \"HTTP %{http_code} -> %{redirect_url}\n\" http://127.0.0.1/"

hdr "№5 Клиент -> https://portal.test ДО установки корня УЦ"
run client no "$C https://portal.test/"
run client no "openssl s_client -connect portal.test:443 -servername portal.test -verify_hostname portal.test -CAfile $SYS </dev/null 2>/dev/null | grep -E \"Verify return code\""

hdr "№1 Клиент -> https://portal.test ПОСЛЕ установки корня УЦ"
run client yes "$C https://portal.test/"
run client yes "curl -sS https://portal.test/ | grep -o \"<h1>.*</h1>\""
run client yes "openssl s_client -connect portal.test:443 -servername portal.test -verify_hostname portal.test -CAfile $SYS </dev/null 2>/dev/null | grep -E \"^subject=|^issuer=|Protocol|Cipher is|Verify return code|Peer signature type|Negotiated TLS1.3 group\""

hdr "Доп. Обращение по IP вместо имени (имя не совпадает с SAN)"
run client yes "$C https://172.16.10.10/"

hdr "Доп. Рабочая станция LAN -> https://portal.test (R4)"
run ws yes "$C https://portal.test/"

hdr "№2 Клиент -> веб-сервер TCP 80"
run client no "curl -sS --connect-timeout 3 http://portal.test/; echo exit=\$?"
hdr "№3 Клиент -> работающий сервис LAN 10.10.10.30:8080"
run client no "curl -sS --connect-timeout 3 http://10.10.10.30:8080/; echo exit=\$?"
hdr "№4 Веб-сервер DMZ -> тот же сервис LAN 10.10.10.30:8080"
run web no "curl -sS --connect-timeout 3 http://10.10.10.30:8080/; echo exit=\$?"
hdr "Доп. Клиент -> DMZ на другой порт (22) — запрет по умолчанию"
run client no "curl -sS --connect-timeout 3 telnet://172.16.10.10:22 </dev/null; echo exit=\$?"

hdr "Журнал межсетевого экрана (journal ядра, первые записи каждой блокировки)"
dmesg -T | grep FW-DENY | awk '!seen[$0 ~ /R2/ ? "R2" : $0 ~ /R3/ ? "R3" : $0 ~ /R5/ ? "R5" : "R0"]++'
hdr "Счётчики правил"
nsenter --net=/run/netns/fw nft list chain inet filter forward | grep -E "counter"
