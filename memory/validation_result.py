from dataclasses import dataclass

from memory.file_relationship import FileRelationship


@dataclass
class ValidationResult:
    relationship: FileRelationship
    status: str
    reason: str