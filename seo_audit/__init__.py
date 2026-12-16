"""SEO audit tool package."""

from .auditor import AuditResult, audit_url, parse_html

__all__ = ["AuditResult", "audit_url", "parse_html"]
__version__ = "0.1.0"
