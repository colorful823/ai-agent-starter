# Retrieval Notes

## Knowledge Base Scope

The local knowledge base stores internal markdown documents and supports semantic retrieval.

## Retrieval Behavior

- Use similarity search against the local vector database.
- Return top related snippets with source metadata.
- Keep retrieval result formatting readable for terminal output.

## Expected Query Example

Query: `project guidelines`  
Expected: snippets from internal documents that include project-level standards.
