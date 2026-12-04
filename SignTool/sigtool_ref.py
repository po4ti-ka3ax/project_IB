#!/usr/bin/env python3
"""Эталонная реализация SignTool на Python с тем же CLI и форматами файлов
(PKCS#8 / SPKI PEM, двоичная подпись RSA-PSS, MGF1-SHA-256, соль 32 байта = как RSASignaturePadding.Pss в .NET).
Нужна для перекрёстной проверки: подпись, созданная одной реализацией, проверяется другой."""
import hashlib, sys
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

PSS = padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=32)
fp = lambda k: hashlib.sha256(k.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)).hexdigest()
fh = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()

def main(a):
    if a[0] == "keygen":
        k = rsa.generate_private_key(65537, int(a[3]) if len(a) > 3 else 3072)
        open(a[1], "wb").write(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        open(a[2], "wb").write(k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
        print(f"Ключевая пара RSA-{k.key_size} создана, отпечаток открытого ключа: {fp(k.public_key())}"); return 0
    if a[0] == "sign":
        f, kp, sp = a[1:4]
        k = serialization.load_pem_private_key(open(kp, "rb").read(), None)
        sig = k.sign(open(f, "rb").read(), PSS, hashes.SHA256()); open(sp, "wb").write(sig)
        print(f"SHA-256 файла: {fh(f)}\nПодпись записана: {sp} ({len(sig)} байт)"); return 0
    if a[0] == "verify":
        f, sp, kp = a[1:4]
        pem = open(kp, "rb").read()
        if b"PRIVATE KEY" in pem: print("ОШИБКА: проверяющей стороне нужен только открытый ключ"); return 2
        k = serialization.load_pem_public_key(pem); sig = open(sp, "rb").read()
        print(f"SHA-256 файла: {fh(f)}\nОткрытый ключ: {fp(k)}")
        try: k.verify(sig, open(f, "rb").read(), PSS, hashes.SHA256()); ok = True
        except InvalidSignature: ok = False
        print("РЕЗУЛЬТАТ: подпись ДЕЙСТВИТЕЛЬНА" if ok else "РЕЗУЛЬТАТ: подпись НЕДЕЙСТВИТЕЛЬНА"); return 0 if ok else 1
    print(__doc__); return 2

sys.exit(main(sys.argv[1:]))
