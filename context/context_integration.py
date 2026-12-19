from typing import Any, Dict, List

from memory.file_relationship import FileRelationship


class ContextIntegration:

    def __init__(
        self,
        prepared_context: Dict[str, Any],
        memory_relationships: List[FileRelationship]
    ):
        self.prepared_context = prepared_context
        self.memory_relationships = memory_relationships

    def _format_memory_context(self) -> str:
        if not self.memory_relationships:
            return "No historical file relationships are available."

        lines = [
            "Historical File Relationships:",
            ""
        ]

        for relationship in self.memory_relationships:
            lines.append(
                f"Source File: {relationship.source_file}"
            )
            lines.append(
                f"Impacted File: {relationship.impacted_file}"
            )
            lines.append(
                f"Evidence Type: {relationship.evidence_type}"
            )
            lines.append(
                f"Evidence: {relationship.evidence}"
            )
            lines.append("")

        return "\n".join(lines)

    def integrate(self) -> Dict[str, Any]:
        integrated_context = self.prepared_context.copy()

        integrated_context["memory_context"] = (
            self._format_memory_context()
        )

        return integrated_context