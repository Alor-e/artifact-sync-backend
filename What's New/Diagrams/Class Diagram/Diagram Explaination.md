# Analysis Memory – Class Diagram Documentation

## 1. Overview

The Analysis Memory component introduces a persistent memory mechanism into ArtifactSync to maintain file relationships across different commits.

Instead of analyzing every dependency from scratch, the system stores previously identified relationships between source files and impacted files. When a new commit is analyzed, these relationships can be retrieved and validated to provide additional context for the impact analysis process.

This document explains the classes, their responsibilities, attributes, methods, and relationships represented in the Analysis Memory Class Diagram.

---

## 2. Data Model

### 2.1 FileRelationship

**Purpose:**

Represents a single relationship between a source file and an impacted file.

It is the main data structure used to store dependency information in the Analysis Memory.

**Attributes:**

- `source_file`: The file that introduces or represents the relationship.
- `impacted_file`: The file affected by the source file.
- `evidence_type`: Identifies the type of evidence supporting the relationship, such as structural or semantic evidence.
- `evidence`: Contains the explanation or supporting information for the identified relationship.

Each relationship is stored independently, allowing the system to manage and validate individual file dependencies.

### 2.2 ValidationResult

**Purpose:**

Represents the result of validating a previously stored file relationship.

It connects a relationship with its validation outcome and the reason behind that outcome.

**Attributes:**

- `relationship`: The FileRelationship being validated.
- `status`: Indicates the validation outcome, such as valid, invalid, or unresolved.
- `reason`: Explains why the relationship received its validation status.

This class allows the system to distinguish between relationships that remain valid, relationships that are no longer valid, and relationships that cannot be conclusively verified.

---

## 3. Memory Management

### 3.1 AnalysisMemory

**Purpose:**

Acts as the main interface for managing the Analysis Memory functionality.

It coordinates memory storage and relationship validation without requiring the main application to interact directly with the MemoryStore or MemoryValidator classes.

**Attributes:**

- `memory_store`: Reference to the MemoryStore responsible for persistent storage.
- `memory_validator`: Reference to the MemoryValidator responsible for validating stored relationships.

**Methods:**

- `retrieve_relationships(source_files)`: Retrieves historical relationships associated with the specified source files and coordinates their validation.
- `store_relationships(relationships)`: Stores newly extracted relationships in the memory.
- `apply_validation_results(results)`: Applies validation outcomes to previously stored relationships and updates the memory accordingly.

**Responsibility:**

AnalysisMemory provides a centralized interface between the main application, persistent storage, and the validation process.

### 3.2 MemoryStore

**Purpose:**

Handles persistent storage of file relationships using a JSON file.

The memory file is maintained inside the repository under:

`.artifact-sync/memory.json`

**Attributes:**

- `file_path`: Specifies the location of the memory JSON file.

**Methods:**

- `load()`: Loads previously stored relationships from the memory file.
- `save(relationships)`: Saves new relationships and updates the existing memory while avoiding duplicate entries.
- `load_and_remove(source_files)`: Loads and temporarily removes relationships associated with the specified source files, allowing them to be processed separately during validation.

**Responsibility:**

MemoryStore is responsible only for memory persistence and retrieval operations. Relationship validation and analysis decisions are handled by other components.

---

## 4. Relationship Validation

### 4.1 MemoryValidator

**Purpose:**

Validates previously stored file relationships to determine whether they are still applicable to the current repository state.

Validation is performed using the current repository files and the existing ROOT_PATH configuration.

**Methods:**

- `validate_relationships(relationships)`: Coordinates the validation process for a collection of relationships.
- `read_file_content(file_path)`: Reads the content of a repository file.
- `extract_file_overview(file_path)`: Produces a summarized overview of a file to provide additional context during semantic validation.
- `resolve_file_path(file_path)`: Resolves a stored file path to its corresponding location inside the repository.
- `validate_structural_relationship(relationship)`: Validates relationships using deterministic structural checks.
- `validate_semantic_relationship(relationship)`: Validates relationships that require semantic understanding and additional contextual analysis.

**Validation Approach:**

The validator distinguishes between two types of relationships:

1. **Structural Relationships:** Validated using deterministic checks based on the repository structure and available source information.
2. **Semantic Relationships:** Require deeper understanding of file content and may use LLM-based validation.

The validation process produces a ValidationResult for each relationship.

---

## 5. Existing Components

### 5.1 prepare_context

**Purpose:**

Responsible for preparing the initial repository context required by the impact analysis process.

**Method:**

- `prepare()`: Collects and prepares the required context, such as repository structure, README information, and commit differences.

### 5.2 run_analysis

**Purpose:**

Represents the main analysis execution workflow.

It coordinates context preparation, memory retrieval, impact analysis, refinement, and relationship extraction.

### 5.3 AsyncUnifiedChatManager

**Purpose:**

Manages the asynchronous LLM chat sessions used throughout the analysis process.

**Attribute:**

- `relationship_extraction_chat`: Stores the chat session dedicated to extracting file relationships from the completed impact analysis results.

**Method:**

- `get_relationship_extraction_chat()`: Creates the relationship extraction chat session when needed and reuses the existing session when available.

**Responsibility:**

The relationship extraction chat identifies source-to-impacted file relationships based on the completed analysis results without repeating the original impact analysis.

---

## 6. Context Integration

### 6.1 ContextIntegration

**Purpose:**

Integrates historical relationships retrieved from Analysis Memory into the prepared repository context.

This allows the existing impact analysis workflow to benefit from previously identified dependencies.

**Methods:**

- `_format_memory_context()`: Formats the retrieved relationships into a readable context representation.
- `integrate()`: Combines the prepared repository context with the formatted memory information and returns the integrated context.

**Responsibility:**

ContextIntegration acts as the connection between historical memory information and the existing analysis workflow.

---

## 7. Main Module

**Purpose:**

The Main Module coordinates the overall execution of the backend and connects the existing ArtifactSync workflow with the new Analysis Memory functionality.

### Methods

- `_get_memory_source_files(diffs)`: Examines commit differences and identifies the source files that should participate in memory processing. It distinguishes active source files from obsolete paths resulting from deleted or renamed files.
- `_prepare_integrated_context(config, context_bundle)`: Initializes AnalysisMemory, retrieves historical relationships for the active source files, and passes them to ContextIntegration to prepare the integrated context.
- `run_analysis()`: Executes the impact analysis workflow, including context preparation, historical memory retrieval, impact analysis, refinement, relationship extraction, and memory storage.
- `run_fix()`: Executes the existing code-fix workflow.

**Responsibility:**

The Main Module coordinates the different components while keeping memory storage and validation logic encapsulated within AnalysisMemory.

---

## 8. Class Relationships

The diagram illustrates the following relationships:

### AnalysisMemory and MemoryStore

AnalysisMemory owns and manages a MemoryStore instance through composition.

This means that AnalysisMemory is responsible for coordinating the storage operations required by the memory system.

### AnalysisMemory and MemoryValidator

AnalysisMemory also owns and manages a MemoryValidator instance through composition.

It delegates relationship validation to this component instead of implementing validation logic directly.

### MemoryStore and FileRelationship

MemoryStore loads and saves collections of FileRelationship objects.

### AnalysisMemory and FileRelationship

AnalysisMemory manages the relationships retrieved from historical memory and the newly extracted relationships that need to be stored.

### MemoryValidator and ValidationResult

MemoryValidator produces validation results describing the outcome of each relationship validation operation.

### ValidationResult and FileRelationship

Each ValidationResult describes one specific FileRelationship and provides its validation status and reason.

### Main Workflow Dependencies

The run_analysis process depends on the following components:

- prepare_context for preparing repository information.
- AnalysisMemory for retrieving and storing historical relationships.
- ContextIntegration for merging memory information into the analysis context.
- AsyncUnifiedChatManager for managing the LLM sessions used during analysis and relationship extraction.

---

## 9. Overall Workflow

The following sequence describes how the Analysis Memory components interact during a new commit analysis:

1. **Get Commit Differences:** The system retrieves the differences introduced by the current commit.
2. **Identify Changed Source Files:** The Main Module extracts the relevant active and obsolete source file paths.
3. **Initialize Analysis Memory:** AnalysisMemory is initialized to manage memory operations.
4. **Retrieve Historical Relationships:** Previously stored relationships associated with active source files are retrieved.
5. **Validate Relationships:** MemoryValidator checks the retrieved relationships against the current repository state.
6. **Update Memory:** Validation outcomes are applied, retaining valid and unresolved relationships while excluding invalid ones.
7. **Integrate Historical Context:** ContextIntegration formats and combines the retrieved relationships with the prepared repository context.
8. **Execute Impact Analysis:** The integrated context is passed to the existing impact analysis workflow.
9. **Extract New Relationships:** After the analysis is completed, the relationship extraction chat identifies new source-to-impacted file relationships.
10. **Store New Relationships:** The extracted relationships are converted into FileRelationship objects and stored through AnalysisMemory.

This workflow enables ArtifactSync to maintain useful historical dependency information across commits and reuse it during future impact analysis operations.

---

## 10. Design Notes

- AnalysisMemory is the central interface for memory operations.
- MemoryStore is responsible for persistent JSON storage.
- MemoryValidator is responsible for validating historical relationships.
- ContextIntegration connects historical memory with the existing analysis context.
- AsyncUnifiedChatManager provides a dedicated chat session for relationship extraction.
- The Main Module coordinates the workflow without directly managing MemoryStore or MemoryValidator instances.
- Rename and Delete relationship-management operations are reserved for a future implementation.
-