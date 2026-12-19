import json
from pathlib import Path
from typing import List

from memory.file_relationship import FileRelationship


class MemoryStore:
    def __init__(self, file_path: Path):
        self.file_path = Path(file_path)

    def _read_data(self) -> dict:
        if not self.file_path.exists():
            return {"relationships": {}}

        try:
            with self.file_path.open("r", encoding="utf-8") as file:
                data = json.load(file)

            if not isinstance(data, dict):
                raise ValueError("Invalid memory file format.")

            if not isinstance(data.get("relationships"), dict):
                raise ValueError("Invalid relationships structure.")

            return data

        except (json.JSONDecodeError, OSError) as error:
            raise ValueError(
                f"Could not read memory file: {error}"
            ) from error

    def _write_data(self, data: dict) -> None:
        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with self.file_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=4, ensure_ascii=False)

    def save(
        self,
        relationships: List[FileRelationship],
        source_files: List[str]
    ) -> None:

        data = self._read_data()
        stored_relationships = data["relationships"]

        # Merge new relationships without removing existing ones.
        for relationship in relationships:
            source = relationship.source_file

            if source not in source_files:
                continue

            if source not in stored_relationships:
                stored_relationships[source] = []

            new_relationship = {
                "impacted_file": relationship.impacted_file,
                "evidence_type": relationship.evidence_type,
                "evidence": relationship.evidence
            }

            # Avoid storing duplicate relationships.
            if new_relationship not in stored_relationships[source]:
                stored_relationships[source].append(new_relationship)

        self._write_data(data)

    def load(
        self,
        source_files: List[str]
    ) -> List[FileRelationship]:

        data = self._read_data()
        stored_relationships = data["relationships"]

        relationships = []

        for source in source_files:
            source_relationships = stored_relationships.get(source, [])

            for item in source_relationships:
                relationships.append(
                    FileRelationship(
                        source_file=source,
                        impacted_file=item["impacted_file"],
                        evidence_type=item["evidence_type"],
                        evidence=item["evidence"]
                    )
                )

        return relationships

    def load_and_remove(
        self,
        source_files: List[str]
    ) -> List[FileRelationship]:

        data = self._read_data()
        stored_relationships = data["relationships"]

        relationships = []

        for source in source_files:
            source_relationships = stored_relationships.pop(source, [])

            for item in source_relationships:
                relationships.append(
                    FileRelationship(
                        source_file=source,
                        impacted_file=item["impacted_file"],
                        evidence_type=item["evidence_type"],
                        evidence=item["evidence"]
                    )
                )

        self._write_data(data)

        return relationships