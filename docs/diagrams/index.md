# Architecture Diagrams

Complementary diagrams for Ralph Orchestrator's architecture documentation.
Diagrams are authored in [D2](https://d2lang.com/) and [PlantUML](https://plantuml.com/),
exported to SVG and PNG.
Colors follow the [JRP Design System](https://joserprieto.dev) token palette.

## Architecture

Cross-cutting architectural patterns (v0.7.0).

| Diagram | Description | Source | ADR |
|---------|-------------|--------|-----|
| [hexagonal](architecture/hexagonal.svg) | Hexagonal Architecture — all layers, ports, adapters, and composition root | [PlantUML](architecture/hexagonal.puml) | [ADR-018](../architecture/ADR-018-composition-over-inheritance-backends.md) |
| [strategy](architecture/strategy.svg) | Strategy Pattern — consistent application across all port/adapter pairs | [PlantUML](architecture/strategy.puml) | [ADR-019](../architecture/ADR-019-strategy-output-processing.md) |
| [composition-root](architecture/composition-root.svg) | Composition Root — DI wiring sequence from CLI to Orchestrator | [PlantUML](architecture/composition-root.puml) | [ADR-018](../architecture/ADR-018-composition-over-inheritance-backends.md), [ADR-019](../architecture/ADR-019-strategy-output-processing.md) |

## Backends

Composition architecture, Strategy pattern, and execution lifecycle (v0.7.0).

### Class / Component Diagrams

| Diagram | Description | Source | ADR |
|---------|-------------|--------|-----|
| [hierarchy-before](backends/hierarchy-before.svg) | Class hierarchy before refactoring (deprecated in Clay) | [D2](backends/hierarchy-before.d2), [PlantUML](backends/hierarchy-before.puml) | [ADR-018](../architecture/ADR-018-composition-over-inheritance-backends.md) |
| [composition](backends/composition.svg) | Composition architecture after refactoring (new in Fern) | [D2](backends/composition.d2), [PlantUML](backends/composition.puml) | [ADR-018](../architecture/ADR-018-composition-over-inheritance-backends.md), [ADR-019](../architecture/ADR-019-strategy-output-processing.md), [ADR-020](../architecture/ADR-020-stream-events-adapters-layer.md) |
| [strategy-flow](backends/strategy-flow.svg) | Strategy pattern for output line processing | [D2](backends/strategy-flow.d2), [PlantUML](backends/strategy-flow.puml) | [ADR-019](../architecture/ADR-019-strategy-output-processing.md) |

### Sequence Diagrams

| Diagram | Description | Source | ADR |
|---------|-------------|--------|-----|
| [sequence-text-mode](backends/sequence-text-mode.svg) | Execution lifecycle — text mode (no processor) | [PlantUML](backends/sequence-text-mode.puml) | [ADR-018](../architecture/ADR-018-composition-over-inheritance-backends.md) |
| [sequence-stream-json](backends/sequence-stream-json.svg) | Execution lifecycle — stream-json mode (Strategy) | [PlantUML](backends/sequence-stream-json.puml) | [ADR-019](../architecture/ADR-019-strategy-output-processing.md) |

## Verification

Phase verification agents and consensus mechanism (v0.6.0).

| Diagram | Description | Source | ADR |
|---------|-------------|--------|-----|
| [consensus](verification/consensus.svg) | Consensus mechanism for multi-agent verification | [D2](verification/consensus.d2) | [ADR-016](../architecture/ADR-016-phase-verification-agents.md) |
| [flow](verification/flow.svg) | Verification execution flow within the orchestration loop | [D2](verification/flow.d2) | [ADR-016](../architecture/ADR-016-phase-verification-agents.md) |

## Color Palette Reference

| Token | Hex | Usage in diagrams |
|-------|-----|-------------------|
| Sage 600 | `#3d5a3d` | Existing elements, brand |
| Fern 500 | `#2d6a2d` | New elements, success |
| Slate 500 | `#3a5a7a` | Contracts (ports), info |
| Clay 500 | `#8a3a3a` | Deprecated, removed |
| Honey 400 | `#8a7a2a` | Decision points, warning |
| Moss 50 | `#ebf0ec` | Container backgrounds |
| Moss 800 | `#141a14` | Text primary |

## Rebuilding Diagrams

### D2 (v0.7+)

```bash
for f in **/*.d2; do
  d2 "$f" "${f%.d2}.svg"
  d2 "$f" "${f%.d2}.png"
done
```

### PlantUML (v1.2026+)

```bash
find . -name "*.puml" -exec plantuml -tsvg {} \;
find . -name "*.puml" -exec plantuml -tpng {} \;
```
