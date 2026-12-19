from pathlib import Path
from typing import List

from memory.file_relationship import FileRelationship
from memory.memory_store import MemoryStore
from memory.memory_validator import MemoryValidator


class AnalysisMemory:
    def __init__(self, root_path: str):
        root = Path(root_path).resolve()
        memory_path = root / ".artifact-sync" / "memory.json"

        self.memory_store = MemoryStore(memory_path)
        self.memory_validator = MemoryValidator(root)

    def retrieve(self, source_files: List[str]) -> List[FileRelationship]:
        return self.apply_validation_results(source_files)

    def store(
        self,
        relationships: List[FileRelationship],
        source_files: List[str]
    ) -> None:
        self.memory_store.save(relationships, source_files)

    def apply_validation_results(
        self,
        source_files: List[str]
    ) -> List[FileRelationship]:

        # Step 1: Retrieve and remove old relationships.
        old_relationships = self.memory_store.load_and_remove(
            source_files
        )

        # Step 2: Validate the retrieved relationships.
        try:
            validation_results = self.memory_validator.validate_relationships(
                old_relationships
            )

            # Step 3: Keep only valid and unresolved relationships.
            remaining_relationships = [
                result.relationship
                for result in validation_results
                if result.status in {"valid", "unresolved"}
            ]

        except Exception:
            # Restore old relationships if validation fails.
            self.store(old_relationships, source_files)
            raise

        # Step 4: Add the remaining relationships back to memory.
        self.store(remaining_relationships, source_files)

        # Step 5: Return the updated relationships.
        return self.memory_store.load(source_files)