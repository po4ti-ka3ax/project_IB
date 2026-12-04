#!/bin/sh
# Учебный удостоверяющий центр и сертификат веб-сервера portal.test
set -eu
cd "$(dirname "$0")"
mkdir -p out && cd out

# 1. Корневой ключ и самоподписанный сертификат учебного УЦ
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out ca.key
openssl req -x509 -new -key ca.key -sha256 -days 3650 -out ca.crt \
  -subj "/C=KZ/O=OIB Lab/CN=OIB Lab Root CA" \
  -addext "basicConstraints=critical,CA:TRUE" \
  -addext "keyUsage=critical,keyCertSign,cRLSign" \
  -addext "subjectKeyIdentifier=hash"

# 2. Ключ и запрос на сертификат веб-сервера
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out portal.key
openssl req -new -key portal.key -out portal.csr -subj "/C=KZ/O=OIB Lab/CN=portal.test"

# 3. УЦ подписывает запрос: имя в SAN, назначение — только аутентификация сервера
cat > portal.ext <<EXT
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=DNS:portal.test
authorityKeyIdentifier=keyid
subjectKeyIdentifier=hash
EXT
openssl x509 -req -in portal.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
  -days 397 -sha256 -extfile portal.ext -out portal.crt

# 4. Самопроверка цепочки
openssl verify -CAfile ca.crt -verify_hostname portal.test portal.crt
chmod 600 ca.key portal.key
