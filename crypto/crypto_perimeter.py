from hashlib import sha256
import hmac
from secrets import token_bytes

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def check(name, condition):
    if not condition:
        raise AssertionError(name)
    print(f"OK  {name}")


def rejects(name, expected_error, operation):
    try:
        operation()
    except expected_error:
        print(f"OK  {name}")
        return
    raise AssertionError(name)


message = b"event=login;status=allowed"
modified = b"event=login;status=denied"
aad = b"source=gateway-01"

# Один новый ключ AES на один отчёт.
aes_key = AESGCM.generate_key(bit_length=256)
nonce = token_bytes(12)
encrypted = AESGCM(aes_key).encrypt(nonce, message, aad)

# Защита ключа AES открытым ключом получателя.
recipient = rsa.generate_private_key(public_exponent=65537, key_size=3072)
oaep = padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None)
wrapped_key = recipient.public_key().encrypt(aes_key, oaep)
restored_key = recipient.decrypt(wrapped_key, oaep)
check("RSA-OAEP: ключ восстановлен", restored_key == aes_key)

aes = AESGCM(restored_key)
check("AES-GCM: отчёт восстановлен", aes.decrypt(nonce, encrypted, aad) == message)
tampered = bytes([encrypted[0] ^ 1]) + encrypted[1:]
rejects("AES-GCM: изменённый шифртекст отклонён", InvalidTag,
        lambda: aes.decrypt(nonce, tampered, aad))
rejects("AES-GCM: изменённый источник отклонён", InvalidTag,
        lambda: aes.decrypt(nonce, encrypted, b"source=gateway-02"))

reference = sha256(message).hexdigest()
check("SHA-256: контрольный вектор",
      sha256(b"abc").hexdigest() == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
check("SHA-256: изменение обнаружено", sha256(modified).hexdigest() != reference)

mac_key = token_bytes(32)
mac = hmac.digest(mac_key, message, "sha256")
check("HMAC: исходное сообщение принято",
      hmac.compare_digest(mac, hmac.digest(mac_key, message, "sha256")))
check("HMAC: изменённое сообщение отклонено",
      not hmac.compare_digest(mac, hmac.digest(mac_key, modified, "sha256")))

# Подпись формируется отдельным закрытым ключом отправителя.
sender = rsa.generate_private_key(public_exponent=65537, key_size=3072)
pss = padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH)
signature = sender.sign(message, pss, hashes.SHA256())
verification_key = sender.public_key()
verification_key.verify(signature, message, pss, hashes.SHA256())
print("OK  RSA-PSS: подпись подтверждена")
rejects("RSA-PSS: изменённый отчёт отклонён", InvalidSignature,
        lambda: verification_key.verify(signature, modified, pss, hashes.SHA256()))

print(f"Размеры, байт: отчёт={len(message)}, nonce={len(nonce)}, "
      f"шифртекст с тегом={len(encrypted)}, ключ RSA-OAEP={len(wrapped_key)}, "
      f"подпись={len(signature)}")
