# Проект «Защита сетевого периметра и методы криптографии»

| Папка | Содержимое |
|---|---|
| firewall/ | nftables.conf — правила МЭ R0–R5 с журналированием |
| pki/ | make_pki.sh — учебный УЦ и сертификат portal.test; out/ — ca.crt, portal.crt (ключи не включены, сгенерируйте заново) |
| nginx/ | portal.test.conf — HTTPS для ВМ веб-сервера |
| stand/ | up.sh / tests.sh / down.sh — стенд на netns Linux, protocol.txt — фактический протокол |
| SignTool/ | Program.cs (.NET 8), run_tests.sh/.ps1, sigtool_ref.py — эталон для перекрёстной проверки |
| crypto/ | crypto_perimeter.py и run_output.txt |
| report/index.html | отчёт — веб-приложение на 8 страниц |

Запуск стенда: `sudo ./pki/make_pki.sh && sudo ./stand/up.sh && sudo ./stand/tests.sh`
C#: `cd SignTool && ./run_tests.sh` (нужен .NET 8 SDK).
