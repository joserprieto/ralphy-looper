# ADR-004: Anti-Corruption Layer for Configuration (YAML ACL)

**Status**: Accepted
**Date**: 2026-02-08
**Deciders**: Ralph Genesis Team

## Context

Ralph Orchestrator is configured via a YAML file (`ralph.yaml`) that users edit to define phases, backend settings, and
orchestration parameters. The external YAML structure is designed for human ergonomics (nested sections, optional
fields, sensible defaults), which differs from what the internal domain logic needs (flat, validated, type-safe,
immutable values).

If the application code directly consumed raw YAML dictionaries, several problems would arise:

- Every module that reads configuration would need to handle missing keys, type coercion, and default values
  independently.
- Changing the YAML schema (e.g., renaming a key, restructuring sections) would require modifications throughout the
  codebase.
- Testing would require constructing YAML-shaped dictionaries rather than type-safe dataclass instances.
- No compile-time or IDE assistance for configuration field names and types.
- Future support for alternative formats (TOML, JSON, environment variables) would require duplicating the
  parsing-and-defaulting logic.

## Decision

We implement an **Anti-Corruption Layer (ACL)** pattern for configuration:

1. **Internal configuration types** are defined as frozen dataclasses in `ralph/ports/config.py`:
    - `PhaseConfig` -- immutable dataclass with `id`, `prompt` (Path), `name` (optional), and `max_iterations` (
      optional).
    - `OrchestratorConfig` -- immutable dataclass with all orchestration parameters, backend settings, and path
      configuration. Uses `tuple` for sequences (not `list`) to ensure immutability. Provides sensible defaults for all
      optional fields.

2. **`ConfigPort` protocol** defines the loading contract: `load(path: Path) -> OrchestratorConfig`.

3. **`YamlConfigLoader`** (`ralph/adapters/config/yaml_loader.py`) implements `ConfigPort` and acts as the ACL:
    - Reads and parses YAML via `yaml.safe_load()`.
    - Validates required fields (backend name/command, at least one phase, phase id and prompt).
    - Merges user values with default dictionaries (`DEFAULT_ORCHESTRATOR`, `DEFAULT_BACKEND`, `DEFAULT_PATHS`).
    - Translates the raw dictionary into `OrchestratorConfig` and `PhaseConfig` instances.
    - Resolves relative prompt paths against the config file's parent directory.
    - Raises `ConfigError` with descriptive messages for all failure modes.

4. **The application layer** (`Orchestrator`, state manager, CLI) only ever receives `OrchestratorConfig` -- it has no
   awareness of YAML, dictionaries, or file parsing.

## Alternatives Considered

| Alternative                                   | Pros                                                                                                                                                                                                                                                                                 | Cons                                                                                                                                                                                                                                              | Verdict                                                                                                                            |
|-----------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------|
| **YAML ACL with frozen dataclasses (chosen)** | Strong type safety via dataclasses; immutable config prevents accidental mutation during execution; ACL isolates YAML format changes; centralized validation and defaults; `frozen=True` catches bugs where code tries to modify config; IDE autocomplete works on all config fields | Requires maintaining both the YAML schema and the dataclass definitions; adding a config field touches three places (dataclass, loader translation, YAML defaults); frozen dataclasses require replacing the entire object to "change" a value    | **Selected**                                                                                                                       |
| Direct YAML dict usage throughout             | Zero translation code; direct access to parsed YAML; fastest to implement initially                                                                                                                                                                                                  | No type safety; typos in key names are silent bugs (`config["bakend"]` returns `None`); default handling scattered across consumers; YAML schema changes ripple through entire codebase; no IDE assistance; impossible to freeze/prevent mutation | Rejected: fragile and unmaintainable as config surface grows                                                                       |
| Pydantic models                               | Automatic validation and coercion; JSON Schema generation; serialization built in; widespread community adoption                                                                                                                                                                     | Adds a heavy external dependency for a CLI tool; Pydantic v1-to-v2 migration pain; model definition syntax differs from standard dataclasses; runtime validation overhead on every access; opaque error messages for complex nested validation    | Rejected: the dataclass + manual validation approach is simpler and dependency-free for the current config complexity              |
| TOML instead of YAML                          | Python 3.11+ includes `tomllib` in stdlib; more precise typing than YAML (distinguishes integers from strings); less footgun-prone (no Norway problem); growing Python ecosystem adoption                                                                                            | Less human-friendly for deeply nested structures; TOML's table syntax is unfamiliar to many developers; array-of-tables syntax is verbose; YAML is more widely known in the DevOps/config space; would still need the ACL translation layer       | Rejected: YAML is more accessible to the target audience; the ACL design means switching to TOML later requires only a new adapter |

## Consequences

### Positive

- The orchestrator and all internal code work with strongly-typed, frozen `OrchestratorConfig` instances. Typos and type
  errors are caught by type checkers and at dataclass construction time.
- YAML format can evolve independently of the internal domain model. Renaming a YAML key only requires changing the
  `_translate()` method in `YamlConfigLoader`.
- Adding TOML or JSON support in the future requires only a new `ConfigPort` implementation -- the entire application
  layer remains unchanged.
- Validation is centralized in `YamlConfigLoader._validate()`, producing clear, aggregated error messages rather than
  scattered `KeyError` exceptions.
- Default values are explicitly defined in dictionaries (`DEFAULT_ORCHESTRATOR`, `DEFAULT_BACKEND`, `DEFAULT_PATHS`) and
  in the `OrchestratorConfig` dataclass, making them discoverable and documented.

### Negative

- Adding a new configuration field requires changes in three locations: the `OrchestratorConfig` or `PhaseConfig`
  dataclass, the `_translate()` method, and the relevant defaults dictionary. This is a maintenance cost of the ACL
  pattern.
- The frozen dataclass constraint means configuration cannot be modified at runtime (e.g., for dynamic reconfiguration).
  This is intentional but could be limiting if live-reload support is desired in the future.
- The `YamlConfigLoader` at approximately 150 lines is the largest single adapter in the codebase, reflecting the
  complexity of robust configuration translation.

### Neutral

- The `ConfigPort` protocol currently has a single implementation (`YamlConfigLoader`). The protocol exists to document
  the contract and enable future alternatives, not because multiple implementations are needed today.
- Prompt file paths in YAML are resolved relative to the config file's parent directory, not the current working
  directory. This is a deliberate UX choice that makes config files portable.
- The `ConfigError` exception class is defined alongside the port types in `ralph/ports/config.py`, making it part of
  the contract rather than an adapter detail.

## References

- [ralph/ports/config.py](../../ralph/ports/config.py) -- `ConfigPort` protocol, `OrchestratorConfig` and `PhaseConfig`
  frozen dataclasses, `ConfigError`
- [ralph/adapters/config/yaml_loader.py](../../ralph/adapters/config/yaml_loader.py) -- `YamlConfigLoader` ACL
  implementation with validation and translation
- [ralph/adapters/cli/typer_app.py](../../ralph/adapters/cli/typer_app.py) -- CLI entry point where `YamlConfigLoader`
  is instantiated and config is loaded
