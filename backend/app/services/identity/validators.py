"""Identity validation and normalization logic for phone, email, username, IP, and IMEI."""

import ipaddress
import re
from typing import Any

import dns.exception
import dns.resolver
import phonenumbers
from email_validator import EmailNotValidError, validate_email
from phonenumbers import PhoneNumberType, carrier, geocoder

_NUMBER_TYPE_LABELS = {
    PhoneNumberType.FIXED_LINE: "fixed_line",
    PhoneNumberType.MOBILE: "mobile",
    PhoneNumberType.FIXED_LINE_OR_MOBILE: "fixed_line_or_mobile",
    PhoneNumberType.TOLL_FREE: "toll_free",
    PhoneNumberType.PREMIUM_RATE: "premium_rate",
    PhoneNumberType.SHARED_COST: "shared_cost",
    PhoneNumberType.VOIP: "voip",
    PhoneNumberType.PERSONAL_NUMBER: "personal_number",
    PhoneNumberType.PAGER: "pager",
    PhoneNumberType.UAN: "uan",
    PhoneNumberType.VOICEMAIL: "voicemail",
    PhoneNumberType.UNKNOWN: "unknown",
}

_USERNAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9._-]{0,62}[a-z0-9])?$")


def analyze_phone(phone_number: str, default_region: str | None = "IN") -> dict[str, Any]:
    """Parse and validate an international phone number using phonenumbers."""
    raw = phone_number.strip()
    try:
        parsed = phonenumbers.parse(raw, default_region)
    except phonenumbers.NumberParseException as exc:
        return {
            "is_valid": False,
            "is_possible": False,
            "normalized": raw,
            "error": str(exc),
        }

    is_possible = phonenumbers.is_possible_number(parsed)
    is_valid = phonenumbers.is_valid_number(parsed)
    num_type = phonenumbers.number_type(parsed)
    region_code = phonenumbers.region_code_for_number(parsed)

    return {
        "is_valid": is_valid,
        "is_possible": is_possible,
        "normalized": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164),
        "international_format": phonenumbers.format_number(
            parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL
        ),
        "national_format": phonenumbers.format_number(
            parsed, phonenumbers.PhoneNumberFormat.NATIONAL
        ),
        "country_code": parsed.country_code,
        "region_code": region_code,
        "number_type": _NUMBER_TYPE_LABELS.get(num_type, "unknown"),
        "region_description": geocoder.description_for_number(parsed, "en") or None,
        "carrier_name": carrier.name_for_number(parsed, "en") or None,
    }


def _query_dns_records(domain: str) -> dict[str, Any]:
    """Query MX, TXT (SPF), and _dmarc TXT records via dnspython."""
    resolver = dns.resolver.Resolver()
    resolver.lifetime = 4.0
    resolver.timeout = 2.0

    mx_records: list[dict[str, Any]] = []
    spf_records: list[str] = []
    dmarc_records: list[str] = []
    errors: list[str] = []

    try:
        answers = resolver.resolve(domain, "MX")
        for rdata in answers:
            mx_records.append(
                {
                    "preference": int(rdata.preference),
                    "exchange": str(rdata.exchange).rstrip("."),
                }
            )
        mx_records.sort(key=lambda x: x["preference"])
    except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.DNSException) as exc:
        errors.append(f"MX lookup: {type(exc).__name__}")

    try:
        answers = resolver.resolve(domain, "TXT")
        for rdata in answers:
            txt = "".join(s.decode("utf-8", errors="replace") for s in rdata.strings)
            if txt.lower().startswith("v=spf1"):
                spf_records.append(txt)
    except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.DNSException) as exc:
        errors.append(f"SPF lookup: {type(exc).__name__}")

    try:
        answers = resolver.resolve(f"_dmarc.{domain}", "TXT")
        for rdata in answers:
            txt = "".join(s.decode("utf-8", errors="replace") for s in rdata.strings)
            if txt.lower().startswith("v=dmarc1"):
                dmarc_records.append(txt)
    except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.DNSException) as exc:
        errors.append(f"DMARC lookup: {type(exc).__name__}")

    return {
        "mx_records": mx_records,
        "has_mx": len(mx_records) > 0,
        "spf_records": spf_records,
        "has_spf": len(spf_records) > 0,
        "dmarc_records": dmarc_records,
        "has_dmarc": len(dmarc_records) > 0,
        "dns_notes": errors,
    }


def analyze_email(email: str, check_dns: bool = True) -> dict[str, Any]:
    """Validate email syntax, normalize domain, and inspect MX/SPF/DMARC."""
    raw = email.strip()
    try:
        info = validate_email(raw, check_deliverability=False)
    except EmailNotValidError as exc:
        return {
            "is_valid": False,
            "normalized": raw.lower(),
            "error": str(exc),
        }

    domain = info.domain.lower()
    result: dict[str, Any] = {
        "is_valid": True,
        "normalized": info.normalized,
        "local_part": info.local_part,
        "domain": domain,
        "ascii_domain": info.ascii_domain,
    }

    if check_dns:
        result["dns"] = _query_dns_records(info.ascii_domain)
    return result


def normalize_username(username: str) -> dict[str, Any]:
    """Normalize a public handle and validate structural rules."""
    cleaned = username.strip().lstrip("@").lower()
    is_valid = bool(_USERNAME_RE.match(cleaned))
    return {
        "is_valid": is_valid,
        "normalized": cleaned,
        "length": len(cleaned),
    }


def analyze_ip(ip_str: str) -> dict[str, Any]:
    """Validate IPv4/IPv6 address and classify network scope."""
    raw = ip_str.strip()
    try:
        ip_obj = ipaddress.ip_address(raw)
    except ValueError as exc:
        return {
            "is_valid": False,
            "normalized": raw,
            "error": str(exc),
        }

    is_public = not (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )

    return {
        "is_valid": True,
        "normalized": str(ip_obj),
        "version": ip_obj.version,
        "is_public": is_public,
        "is_private": ip_obj.is_private,
        "is_loopback": ip_obj.is_loopback,
        "is_link_local": ip_obj.is_link_local,
        "is_multicast": ip_obj.is_multicast,
        "is_reserved": ip_obj.is_reserved,
    }


def luhn_checksum_valid(digits: str) -> bool:
    """Verify Luhn (mod 10) checksum on a numeric string."""
    total = 0
    reverse_digits = digits[::-1]
    for idx, ch in enumerate(reverse_digits):
        n = int(ch)
        if idx % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def analyze_imei(imei_str: str) -> dict[str, Any]:
    """Perform structural 15-digit IMEI (Luhn) or 16-digit IMEISV validation and TAC extraction."""
    cleaned = re.sub(r"[\s\-]", "", imei_str.strip())
    if not cleaned.isdigit() or len(cleaned) not in (15, 16):
        return {
            "is_valid": False,
            "format_valid": False,
            "format_type": "invalid",
            "luhn_applicable": False,
            "luhn_valid": False,
            "normalized": cleaned,
            "tac": cleaned[:8] if cleaned.isdigit() and len(cleaned) >= 8 else None,
            "error": "IMEI must be 15 digits (IMEI) or 16 digits (IMEISV)",
        }

    tac = cleaned[:8]
    serial_number = cleaned[8:14]

    if len(cleaned) == 16:
        svn = cleaned[14:16]
        return {
            "is_valid": True,
            "format_valid": True,
            "format_type": "IMEISV_16",
            "luhn_applicable": False,
            "luhn_valid": None,
            "normalized": cleaned,
            "tac": tac,
            "serial_number": serial_number,
            "software_version_number": svn,
            "authenticity_note": (
                "16-digit IMEISV uses a 2-digit Software Version Number (SVN) and has no Luhn check digit; does not verify physical device authenticity."
            ),
        }

    luhn_ok = luhn_checksum_valid(cleaned)
    check_digit = cleaned[14]

    return {
        "is_valid": luhn_ok,
        "format_valid": True,
        "format_type": "IMEI_15",
        "luhn_applicable": True,
        "luhn_valid": luhn_ok,
        "normalized": cleaned,
        "tac": tac,
        "serial_number": serial_number,
        "check_digit": check_digit,
        "authenticity_note": (
            "Format and Luhn checksum validity only; does not verify GSMA TAC allocation or physical device authenticity."
        ),
    }
