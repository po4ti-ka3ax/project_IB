# Сценарии 6–8 протокола для Windows (PowerShell). Требуется .NET 8 SDK.
Set-Location $PSScriptRoot
dotnet build -c Release -o bin/out | Out-Null
function T { dotnet bin/out/SignTool.dll @args }
New-Item -ItemType Directory -Force demo | Out-Null; Set-Location demo
"Приказ №17 от 04.12.2026`nСумма к выплате: 1000 KZT`n" | Set-Content -NoNewline -Encoding utf8NoBOM doc.txt
T keygen author.key author.pub; T keygen other.key other.pub
"--- Подписание";                        T sign doc.txt author.key doc.txt.sig
"--- №6 исходный файл";                  T verify doc.txt doc.txt.sig author.pub;          "код=$LASTEXITCODE"
(Get-Content -Raw doc.txt).Replace("1000","9000") | Set-Content -NoNewline -Encoding utf8NoBOM doc_modified.txt
"--- №7 изменён один символ";            T verify doc_modified.txt doc.txt.sig author.pub; "код=$LASTEXITCODE"
"--- №8 другой открытый ключ";           T verify doc.txt doc.txt.sig other.pub;           "код=$LASTEXITCODE"
