# AGENTS.md — code-rag

Python 

## Tests

- All new functionality must include tests.
- Bug fixes must include a regression test that fails without the fix.
- Do not delete existing tests to make a build green. If a test is genuinely wrong, explain why in the PR description.
- Do not weaken assertions (e.g. replacing exact checks with `expect(data).not.toBeNull()`) just to make a flaky test pass.
- Every .py file must have at least one `_test.py` file If no tests are possible (e.g. a package that only defines types), do nothing.

## Scope Discipline

- Do not reformat, rename, or restructure code outside the scope of the requested change.
- Do not bump dependencies unless the task requires it.
- Do not change CI workflows or release tooling unless explicitly asked.
- Before adding a flag or field that controls behavior, find the mechanism that already owns that decision and extend it. Expressing one decision in two places is worse than either place alone, and replacing an established mechanism is a maintainer's call.

## When in Doubt

Stop and ask rather than guessing. It is better to surface a question in the PR description than to invent behavior, fabricate API names, or silence failing checks.

Ask as well when you are *not* in doubt but are about to depart from a documented convention, because that is where confidence is least informative.

## Conventions (repo-specific, enforced)

- Every `*.py` needs top-level comment file overview; every function/method needs docstring with `Args`/`Returns`. Every `*_test.py` file starts with a suite comment, do not put dosctrings on each unit test. Use short concise bullet style, do not put bullet points for every single behavior case and code path.
