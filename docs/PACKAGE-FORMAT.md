# Package Format v1

A package is a directory or ZIP with an UTF-8 `agent-skill.json`, required `SKILL.md`, and optional reference/license files. Manifest top-level keys are strict:

- `schema_version`: integer 1.
- `id`: lowercase stable ID, 1–64 characters.
- `version`: semantic version.
- `name`, `description`, `license`: non-empty strings.
- `authors`: non-empty list of names/handles.
- `provenance`: object describing origin and optional source/revision metadata.
- `compatibility`: object describing supported host versions.
- `capabilities`: closed vocabulary: read_workspace, write_workspace, network_access, shell_execution, secret_access, model_inference.
- `dependencies`, `conflicts`: lists of objects with an `id` and optional exact `version` (v1 supports exact versions or `*`, not range expressions).
- `files`: mapping of every payload relative path (except manifest) to lowercase SHA-256.

Unknown top-level fields and duplicate JSON keys fail closed. Paths must be relative POSIX paths without traversal or backslashes and must be portable to Windows (no reserved device names, invalid characters, trailing dots, or trailing spaces; paths are limited to 240 characters and 32 components). The file list must exactly match payload files. Hashes provide integrity detection only, not publisher authentication or safety guarantees.

ZIP limits: 500 entries, 5 MiB per member, 25 MiB total uncompressed payload, and a bounded compressed archive size. Path length and nesting depth are bounded. Absolute paths, traversal, symlinks, special file types, duplicate/case-colliding paths, and file/directory collisions are rejected. Directory packages reject symbolic links, hard-linked files, and special filesystem entries.
