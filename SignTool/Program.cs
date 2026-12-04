// SignTool — создание и проверка отдельной электронной подписи файла.
// Алгоритм: RSA-PSS (MGF1-SHA-256, соль 32 байта) над SHA-256 содержимого файла.
// Ключи: PEM (закрытый — PKCS#8, открытый — SubjectPublicKeyInfo). Подпись — двоичный файл.
//
//   SignTool keygen <private.pem> <public.pem> [bits]
//   SignTool sign   <file> <private.pem> <file.sig>
//   SignTool verify <file> <file.sig> <trusted_public.pem>
//
// Коды завершения: 0 — успех / подпись действительна, 1 — подпись НЕдействительна, 2 — ошибка.
using System.Security.Cryptography;
using System.Text;

static class Program
{
    const int MinKeyBits = 2048;
    static readonly HashAlgorithmName Hash = HashAlgorithmName.SHA256;
    static readonly RSASignaturePadding Padding = RSASignaturePadding.Pss;

    static int Main(string[] args)
    {
        Console.OutputEncoding = Encoding.UTF8;
        try
        {
            return args switch
            {
                ["keygen", var priv, var pub] => KeyGen(priv, pub, 3072),
                ["keygen", var priv, var pub, var bits] => KeyGen(priv, pub, int.Parse(bits)),
                ["sign", var file, var priv, var sig] => Sign(file, priv, sig),
                ["verify", var file, var sig, var pub] => Verify(file, sig, pub),
                _ => Usage()
            };
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException
                                      or CryptographicException or ArgumentException or FormatException)
        {
            Console.Error.WriteLine($"ОШИБКА: {ex.Message}");
            return 2;
        }
    }

    static int Usage()
    {
        Console.Error.WriteLine("""
            Использование:
              SignTool keygen <private.pem> <public.pem> [bits=3072]
              SignTool sign   <file> <private.pem> <file.sig>
              SignTool verify <file> <file.sig> <trusted_public.pem>
            """);
        return 2;
    }

    static int KeyGen(string privPath, string pubPath, int bits)
    {
        if (bits < MinKeyBits) throw new ArgumentException($"длина ключа должна быть не меньше {MinKeyBits} бит");
        using RSA rsa = RSA.Create(bits);
        File.WriteAllText(privPath, rsa.ExportPkcs8PrivateKeyPem());
        File.WriteAllText(pubPath, rsa.ExportSubjectPublicKeyInfoPem());
        Console.WriteLine($"Ключевая пара RSA-{bits} создана.");
        Console.WriteLine($"  закрытый ключ (хранить у автора): {privPath}");
        Console.WriteLine($"  открытый ключ (передать по доверенному каналу): {pubPath}");
        Console.WriteLine($"  отпечаток открытого ключа SHA-256: {Fingerprint(rsa)}");
        return 0;
    }

    static int Sign(string filePath, string privPath, string sigPath)
    {
        using RSA rsa = LoadKey(privPath, requirePrivate: true);
        byte[] signature;
        using (FileStream data = File.OpenRead(filePath))
            signature = rsa.SignData(data, Hash, Padding);
        File.WriteAllBytes(sigPath, signature);

        Console.WriteLine($"Файл:            {filePath}");
        Console.WriteLine($"SHA-256 файла:   {FileHash(filePath)}");
        Console.WriteLine($"Ключ автора:     {Fingerprint(rsa)}");
        Console.WriteLine($"Подпись записана: {sigPath} ({signature.Length} байт)");
        return 0;
    }

    static int Verify(string filePath, string sigPath, string pubPath)
    {
        using RSA rsa = LoadKey(pubPath, requirePrivate: false);
        byte[] signature = File.ReadAllBytes(sigPath);

        bool valid;
        using (FileStream data = File.OpenRead(filePath))
            valid = signature.Length == rsa.KeySize / 8 && rsa.VerifyData(data, signature, Hash, Padding);

        Console.WriteLine($"Файл:            {filePath}");
        Console.WriteLine($"SHA-256 файла:   {FileHash(filePath)}");
        Console.WriteLine($"Подпись:         {sigPath} ({signature.Length} байт)");
        Console.WriteLine($"Открытый ключ:   {Fingerprint(rsa)}");
        Console.WriteLine(valid
            ? "РЕЗУЛЬТАТ: подпись ДЕЙСТВИТЕЛЬНА — файл не изменён и подписан владельцем закрытого ключа."
            : "РЕЗУЛЬТАТ: подпись НЕДЕЙСТВИТЕЛЬНА — файл изменён, подпись повреждена или ключ не тот.");
        return valid ? 0 : 1;
    }

    static RSA LoadKey(string path, bool requirePrivate)
    {
        string pem = File.ReadAllText(path);
        bool hasPrivate = pem.Contains("PRIVATE KEY", StringComparison.Ordinal);
        if (requirePrivate && !hasPrivate)
            throw new ArgumentException($"{path}: для подписания нужен закрытый ключ");
        if (!requirePrivate && hasPrivate)
            throw new ArgumentException($"{path}: проверяющей стороне передаётся только открытый ключ, а не закрытый");

        RSA rsa = RSA.Create();
        rsa.ImportFromPem(pem);
        int bits = rsa.KeySize;
        if (bits < MinKeyBits)
        {
            rsa.Dispose();
            throw new ArgumentException($"{path}: ключ RSA-{bits} слишком короткий");
        }
        return rsa;
    }

    static string FileHash(string path)
    {
        using FileStream s = File.OpenRead(path);
        return Convert.ToHexString(SHA256.HashData(s)).ToLowerInvariant();
    }

    // Отпечаток = SHA-256 от DER-кодировки открытого ключа; сверяется с автором по доверенному каналу.
    static string Fingerprint(RSA rsa) =>
        Convert.ToHexString(SHA256.HashData(rsa.ExportSubjectPublicKeyInfo())).ToLowerInvariant();
}
