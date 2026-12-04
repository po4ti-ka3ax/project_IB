#!/bin/sh
# Сценарии 6–8 протокола (и подписание). Требуется .NET 8 SDK.
set -u
cd "$(dirname "$0")"
dotnet build -c Release -o bin/out >/dev/null || exit 2
T="dotnet bin/out/SignTool.dll"
mkdir -p demo && cd demo
printf 'Приказ №17 от 04.12.2026\nСумма к выплате: 1000 KZT\n' > doc.txt
$T keygen author.key author.pub
$T keygen other.key other.pub
echo "--- Подписание";                           $T sign   doc.txt author.key doc.txt.sig
echo "--- №6 исходный файл, исходная подпись";    $T verify doc.txt doc.txt.sig author.pub;  echo "код=$?"
sed 's/1000/9000/' doc.txt > doc_modified.txt
echo "--- №7 изменён один символ";                $T verify doc_modified.txt doc.txt.sig author.pub; echo "код=$?"
echo "--- №8 другой открытый ключ";               $T verify doc.txt doc.txt.sig other.pub;   echo "код=$?"
