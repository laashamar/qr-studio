
---

# Instruction: Adding New Logic or Modules (Phase 2 – Extract Content Builders)

## 1. Architecture and Design
- Verify each new builder class has a clear, single responsibility (e.g., WiFi, VCard, Email, Phone, SMS).
- Ensure design aligns with existing architecture patterns (UI/logic separation, registry delegation).
- Check for potential circular dependencies (avoid importing dialogs in builders).
- Confirm no unnecessary coupling to unrelated parts of the system.

## 2. Imports and Dependencies
- Add required imports explicitly in `src/content_builder.py`.
- Remove unused imports from `generator.py` after delegation.
- Ensure external libraries (segno helpers) are necessary and documented.
- Confirm version compatibility of dependencies in `pyproject.toml`.

## 3. Integration
- Introduce `CONTENT_BUILDERS` registry keyed by `config.QR_TYPE_*`.
- Delegate in `GeneratorTab.schedule_preview_refresh()` to `CONTENT_BUILDERS[type_key].build(data)`; keep text/URL inline.
- Validate parameter order, types, and signatures match usage.
- Ensure return values are consistent with expectations.
- Avoid breaking existing public APIs in `generator.py`.

## 4. Data Flow and Side Effects
- Keep builders stateless with `build(form_dict_or_text) -> str`.
- Document intentional side effects (e.g., logging, email fallback).
- Prefer pure functions where possible.
- Ensure consistent error handling (e.g., `AttributeError` fallback to `mailto:`).

## 5. Testing and Verification
- Add `tests/unit/test_content_builder.py` covering helper-happy paths, email fallback, and phone/SMS builders.
- Update generator tests: change `patch("src.generator.segno.helpers.*")` to `patch("src.content_builder.segno.helpers.*")` (3 targets).
- Keep `QRGeneratorWorker` and `QFileDialog` patches intact.
- Run regression tests to confirm existing functionality is unchanged.
- Validate coverage ≥96% for generator+builder combined; ensure overall suite ≥85%.

## 6. Code Hygiene
- Apply consistent naming conventions aligned with the project.
- Remove temporary or experimental code before committing.
- Follow style guidelines (PEP 8, linting, whitespace).
- Ensure `src/content_builder.py` exports only necessary values via `CONTENT_BUILDERS`.

## 7. Documentation
- Add docstrings explaining the purpose of each builder class and the registry.
- Document parameters, return values, and side effects (e.g., email fallback).
- Update system-level documentation (`README.md`, `tests/README.md`) to reflect new responsibilities.
- Provide usage examples for builder invocation.

## 8. Security and Configuration
- Use configuration values (`config.QR_TYPE_*`) instead of hardcoding strings.
- Validate inputs to prevent misuse or injection.
- Ensure sensitive data is handled securely (no direct dialogs in builders).
- Document how configuration can be overridden (environment variables, CLI arguments).

## 9. Maintainability
- Keep builder classes small and focused; avoid over-engineering.
- Ensure code is easy to extend if new QR types are added.
- Avoid duplication by reusing existing abstractions (segno helpers).
- Confirm readability and clarity for future developers.

---

✅ This merged instruction gives you a **single, unified checklist** that applies both generally (for any new module) and specifically (for Phase 2 Content Builder extraction).

Would you like me to also produce a **copy‑ready validation checklist table** (with columns: *Checklist Item*, *Status*, *Notes*) so you can tick off each requirement during implementation?
