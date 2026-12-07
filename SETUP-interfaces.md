# Setup — linters and paper toolchain
> Outside programs edit/commit gates shell out to: the TypeScript linter and the LaTeX toolchain for papers (read interfaces run built-in in pure Python with zero external setup).
> feature: lint-typescript, latex
> enforced-by: core/tools/test/workspace/test_setup_executable.py

The five-part contract: [`SETUP.md`](SETUP.md). A missing tool turns its gate off **silently**, which is why each Verify below produces output rather than a version string.

<!-- steps:start -->

## ESLint + Prettier for TypeScript projects
> feature: `lint-typescript` · agent: yes

Project-local, in every TS project carrying an `eslint.config.js`; each imports `code/eslint.shared.js`
and runs via `node_modules/.bin/eslint`. No global install.

**Precondition** `ls code/isoroll-module/node_modules/.bin/eslint code/voti/node_modules/.bin/eslint`

**Install**
```bash
(cd code/isoroll-module && npm install)
(cd code/voti && npm install)
```

**Verify** — the gate must *bite*, not merely run:
```bash
printf '// test\nconst x = foo(bar());\n' > /tmp/test-lint.ts
(cd code/isoroll-module && node_modules/.bin/eslint /tmp/test-lint.ts)   # expect: 2 calls in one statement
```

## LaTeX toolchain
> feature: `latex` · agent: yes

For `academy/papers/`. The procedure is [`academy/SETUP.md`](academy/SETUP.md), which answers a
question no workspace-level install covers.

**Precondition** `pdflatex --version | head -1`

**Install** — follow [`academy/SETUP.md`](academy/SETUP.md).

**Verify**
```bash
cd academy && make -n 2>/dev/null | head -3 || pdflatex --version | head -1
```

<!-- steps:end -->
