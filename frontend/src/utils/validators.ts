import type { InvestigateInputType, InvestigateServiceType } from "../api/types";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const IPV4_RE =
  /^(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)$/;
const IPV6_RE = /^[0-9a-fA-F:]+:[0-9a-fA-F:]*$/;
const IMEI_RE = /^\d{15}$/;
const PHONE_RE = /^\+?[1-9]\d{6,14}$/;
const DOMAIN_RE = /^(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}$/;

export function detectInputType(raw: string): InvestigateInputType {
  const v = raw.trim();
  const digits = v.replace(/[\s-]/g, "");
  if (EMAIL_RE.test(v)) return "email";
  if (IPV4_RE.test(v) || (v.includes(":") && IPV6_RE.test(v))) return "ip";
  if (IMEI_RE.test(digits) && !v.startsWith("+")) return "imei";
  if (PHONE_RE.test(digits) && (v.startsWith("+") || digits.length >= 10)) return "phone";
  if (DOMAIN_RE.test(v)) return "domain";
  return "username";
}

export function applicableServicesForType(type: InvestigateInputType): InvestigateServiceType[] {
  switch (type) {
    case "phone":
    case "imei":
      return ["identity", "ai"];
    case "domain":
      return ["osint", "ai"];
    case "ip":
      return ["identity", "osint", "location", "ai"];
    case "email":
    case "username":
      return ["identity", "osint", "ai"];
  }
}

export function isSafeHttpUrl(url: string): boolean {
  try {
    const parsed = new URL(url);
    return parsed.protocol === "http:" || parsed.protocol === "https:";
  } catch {
    return false;
  }
}
