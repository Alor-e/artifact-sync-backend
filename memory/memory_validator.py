import re
from pathlib import Path
from typing import List, Optional

from parser.dispatcher import extract_file_overview

from memory.file_relationship import FileRelationship
from memory.validation_result import ValidationResult


class MemoryValidator:
    def __init__(self, root_path):
        self.root_path = Path(root_path).resolve()

    def _resolve_file_path(self, file_path: str) -> Optional[Path]:
        """
        Resolves a file path and ensures it stays inside the repository.
        """
        try:
            full_path = (self.root_path / file_path).resolve()

            # Prevent accessing files outside the repository.
            full_path.relative_to(self.root_path)

            if not full_path.is_file():
                return None

            return full_path

        except (OSError, ValueError, TypeError):
            return None

    def read_file_content(self, file_path: str) -> Optional[str]:
        """
        Reads a file safely from the repository root.
        """
        full_path = self._resolve_file_path(file_path)

        if full_path is None:
            return None

        try:
            return full_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            return None

    def _extract_overview(self, file_path: str) -> Optional[list]:
        """
        Extracts the parser overview from a safely resolved file.
        The parser is responsible for reading the file content.
        """
        full_path = self._resolve_file_path(file_path)

        if full_path is None:
            return None

        overview = extract_file_overview(str(full_path))

        if not isinstance(overview, list):
            return None

        return [
            item for item in overview
            if isinstance(item, dict)
        ]

    def validate_relationships(
        self,
        relationships: List[FileRelationship]
    ) -> List[ValidationResult]:

        results = []

        structural_types = {"import", "symbol", "schema"}

        for relationship in relationships:
            evidence_type = (
                relationship.evidence_type.lower().strip()
            )

            if evidence_type == "semantic":
                result = self.validate_semantic_relationship(
                    relationship
                )

            elif evidence_type in structural_types:
                result = self.validate_structural_relationship(
                    relationship
                )

            else:
                result = ValidationResult(
                    relationship=relationship,
                    status="unresolved",
                    reason=f"Unknown evidence type: {evidence_type}"
                )

            results.append(result)

        return results

    def validate_structural_relationship(
        self,
        relationship: FileRelationship
    ) -> ValidationResult:

        evidence_type = (
            relationship.evidence_type.lower().strip()
        )

        try:
            source_overview = self._extract_overview(
                relationship.source_file
            )

            impacted_overview = self._extract_overview(
                relationship.impacted_file
            )

            if source_overview is None or impacted_overview is None:
                return ValidationResult(
                    relationship=relationship,
                    status="unresolved",
                    reason="Source or impacted file could not be parsed."
                )

            if evidence_type == "import":
                return self._validate_import(
                    relationship,
                    source_overview
                )

            if evidence_type == "symbol":
                return self._validate_symbol(
                    relationship,
                    source_overview,
                    impacted_overview
                )

            if evidence_type == "schema":
                return self._validate_schema(
                    relationship,
                    source_overview,
                    impacted_overview
                )

        except Exception as error:
            return ValidationResult(
                relationship=relationship,
                status="unresolved",
                reason=(
                    "Structural validation failed: "
                    f"{type(error).__name__}: {error}"
                )
            )

        return ValidationResult(
            relationship=relationship,
            status="unresolved",
            reason=f"Unsupported structural evidence type: {evidence_type}"
        )

    @staticmethod
    def _contains_identifier(text: str, identifier: str) -> bool:
        """
        Checks for an identifier without matching it as part of
        a larger identifier.
        """
        if not text or not identifier:
            return False

        pattern = (
            r"(?<![A-Za-z0-9_])"
            + re.escape(identifier)
            + r"(?![A-Za-z0-9_])"
        )

        return re.search(pattern, text, re.IGNORECASE) is not None

    def _validate_import(
        self,
        relationship: FileRelationship,
        source_overview: list
    ) -> ValidationResult:

        import_nodes = [
            item for item in source_overview
            if any(
                keyword in str(item.get("node_type", "")).lower()
                for keyword in ("import", "include", "using")
            )
        ]

        if not import_nodes:
            return ValidationResult(
                relationship=relationship,
                status="unresolved",
                reason="No import information was extracted from the source file."
            )

        impacted_path = Path(relationship.impacted_file)

        impacted_name = impacted_path.stem

        impacted_module = str(
            impacted_path.with_suffix("")
        ).replace("\\", ".").replace("/", ".")

        evidence = (relationship.evidence or "").strip()

        for item in import_nodes:
            header = str(item.get("header") or "")
            body = str(item.get("body") or "")

            import_text = header + "\n" + body

            if (
                self._contains_identifier(import_text, impacted_name)
                or self._contains_identifier(import_text, impacted_module)
                or (
                    evidence
                    and evidence.lower() in import_text.lower()
                )
            ):
                return ValidationResult(
                    relationship=relationship,
                    status="valid",
                    reason="The expected import was found in the source file."
                )

        return ValidationResult(
            relationship=relationship,
            status="invalid",
            reason="The expected import was not found in the extracted import information."
        )

    def _validate_symbol(
        self,
        relationship: FileRelationship,
        source_overview: list,
        impacted_overview: list
    ) -> ValidationResult:

        symbol = (relationship.evidence or "").strip()

        if not symbol or not re.fullmatch(r"[A-Za-z_]\w*", symbol):
            return ValidationResult(
                relationship=relationship,
                status="unresolved",
                reason="The evidence does not contain a recognizable symbol name."
            )

        target_definitions = [
            item for item in impacted_overview
            if str(item.get("name") or "") == symbol
        ]

        if not target_definitions:
            return ValidationResult(
                relationship=relationship,
                status="unresolved",
                reason="The expected symbol definition could not be confirmed."
            )

        source_text = "\n".join(
            str(item.get("header") or "") + "\n"
            + str(item.get("body") or "")
            for item in source_overview
        )

        if self._contains_identifier(source_text, symbol):
            return ValidationResult(
                relationship=relationship,
                status="valid",
                reason="The source file still references the expected symbol."
            )

        return ValidationResult(
            relationship=relationship,
            status="unresolved",
            reason="The expected symbol reference could not be confirmed."
        )

    def _validate_schema(
        self,
        relationship: FileRelationship,
        source_overview: list,
        impacted_overview: list
    ) -> ValidationResult:

        evidence = (relationship.evidence or "").strip()

        if not evidence:
            return ValidationResult(
                relationship=relationship,
                status="unresolved",
                reason="No schema evidence was provided."
            )

        parsed_text = "\n".join(
            str(item.get("header") or "") + "\n"
            + str(item.get("body") or "") + "\n"
            + str(item.get("example") or "")
            for item in source_overview + impacted_overview
        )

        if self._contains_identifier(parsed_text, evidence):
            return ValidationResult(
                relationship=relationship,
                status="valid",
                reason="The schema evidence was found in the parsed structures."
            )

        return ValidationResult(
            relationship=relationship,
            status="unresolved",
            reason=(
                "The schema relationship could not be confirmed "
                "from the available parser overview."
            )
        )

    def validate_semantic_relationship(
        self,
        relationship: FileRelationship
    ) -> ValidationResult:
        """
        Semantic validation is not implemented yet.
        It will require a separate semantic validation mechanism.
        """

        return ValidationResult(
            relationship=relationship,
            status="unresolved",
            reason="Semantic validation is not implemented yet."
        )