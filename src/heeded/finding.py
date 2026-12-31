from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    subject: str
    evidence: str
    action: str
