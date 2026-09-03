import re
from typing import Dict, Any, Optional
from fastapi import HTTPException, status

ALLOWED_TEMPLATE_VARIABLES = {
    "patient_name",
    "doctor_name",
    "appointment_date",
    "appointment_time",
    "clinic_name",
    "recall_date",
    "instruction_title",
}

VARIABLE_REGEX = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")


def validate_and_render_template(
    template_body: str, context: Dict[str, str]
) -> str:
    """
    Şablon gövdesindeki `{{var_name}}` değişkenlerini izin verilen listeye göre doğrular ve değiştirir.
    
    Güvenlik Kuralı:
    Bilinmeyen bir değişken tespit edilirse sessizce yutmak yerine kontrollü
    bir doğrulama hatası (HTTP 400 TEMPLATE_VARIABLE_INVALID) fırlatır.
    """
    found_variables = set(VARIABLE_REGEX.findall(template_body))

    invalid_vars = found_variables - ALLOWED_TEMPLATE_VARIABLES
    if invalid_vars:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"TEMPLATE_VARIABLE_INVALID: Şablonda desteklenmeyen değişken(ler) tespit edildi: {', '.join(sorted(invalid_vars))}. İzin verilen değişkenler: {', '.join(sorted(ALLOWED_TEMPLATE_VARIABLES))}",
        )

    rendered = template_body
    for var in found_variables:
        val = context.get(var, "")
        rendered = rendered.replace(f"{{{{{var}}}}}", str(val))
        rendered = rendered.replace(f"{{{{ {var} }}}}", str(val))

    return rendered
