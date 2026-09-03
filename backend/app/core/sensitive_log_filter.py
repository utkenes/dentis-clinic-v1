import logging
import re

SENSITIVE_PATTERNS = [
    re.compile(r'(?i)("?password"?\s*:\s*)"[^"]+"'),
    re.compile(r'(?i)("?token"?\s*:\s*)"[^"]+"'),
    re.compile(r'(?i)("?access_token"?\s*:\s*)"[^"]+"'),
    re.compile(r'(?i)(bearer\s+)[a-zA-Z0-9\-\._~\+\/]+=*', re.IGNORECASE),
    re.compile(r'(?i)("?authorization"?\s*:\s*)"[^"]+"'),
]


class SensitiveDataFilter(logging.Filter):
    """
    Log çıktılarına şifre, JWT token, authorization header veya hassas anahtarların
    düz metin olarak sızmasını önleyen güvenlik filtresi.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            for pattern in SENSITIVE_PATTERNS:
                record.msg = pattern.sub(r'\1"[REDACTED]"', record.msg)
        return True
