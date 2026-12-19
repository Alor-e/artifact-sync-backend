from dataclasses import dataclass


@dataclass
class FileRelationship:
    source_file: str
    impacted_file: str
    evidence_type: str
    evidence: str