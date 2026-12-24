# Morphstage development guide

Morphstage is an experimental CPU-capable 3D scene studio, not a production renderer. Preserve the shared scene contract, user controls, source/licensing boundaries and the intended art direction.

- Begin with the current task and the relevant files. Use [DESIGN_HANDOFF.md](DESIGN_HANDOFF.md) as the requirement index, especially current status and known defects, rather than loading its entire history on every edit.
- [README](README.md) describes the entry points; [parameters](docs/parameters.md), JSON schema and TypeScript contract define scene behavior. Keep Studio and Blender semantics aligned and avoid duplicating render state.
- For assets, preserve official GNM provenance, exact model version and licenses. Missing model files must be diagnosed and never replaced by a fake person or treated as a successful real-model export.
- For anatomy, clothing, light and composition, use [visual reference gates](docs/reference-quality-gates.md) when relevant. Technical assertions and synthetic tests do not establish visual quality on real GNM assets. Treat classical art and scientific anatomy respectfully.
- Validate affected code and the complete existing test suite using authorized execution or existing CI. Separate asset-independent tests, authentic GNM tests, Blender/render tests and visual evaluation. Keep old failures visible rather than skipping or weakening them to manufacture a green check.
- Favor one shared time/scene model, compact reusable math and explicit coordinate conventions. Keep production output, CPU/memory budgets, deterministic seeds and existing usable features in view. Record measured improvements and limitations beside the relevant design, not in ever-growing startup prompts.

Design references: [NVIDIA Nano Code2Video](https://github.com/NVlabs/nanolize/blob/main/nano-skill/nano-code2video/SKILL.md) and [OpenAI Harness Engineering](https://openai.com/index/harness-engineering/): short entry guidance, scoped context, shared primitives, deterministic execution and independent verification. Do not impose a standalone demo file-count target on the full studio.
