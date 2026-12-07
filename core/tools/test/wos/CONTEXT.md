# wos
> What the workspace declares about itself, and what the session-close ritual really does.

Zero-token, no network; autouse guard in `../conftest.py` keeps tests off the real workspace (unbounded cases carry `@pytest.mark.serial`). Declaration law: `core/SPECS.md` § AD-14 · Close ritual: § AD-09.

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `close/` | Coverage for the session-close ritual: what the script really does, and what the skills claim. |
| `diagram/` | Coverage for the workspace picture, split the way its source is: what it draws, and what it claims. |
| `publish/` | Coverage for the one-way sync: what the floor refuses, and what the destination is left holding. |
| `session/` | The instruments: what a session costs, what fills its window, and what a read was served. |

| File | API | Description |
|------|-----|-------------|
| `test_b6_google_skills.py` | — | B6 regression — every Google-backed tool family has a skill wrapper. |
| `test_deps.py` | — | T0 declared dependencies (core/tools/SPECS.md § Declared dependencies): a third-party import the tool surface uses must be declared, and every tool must run under the workspace venv. |
| `test_features.py` | — | T0 the feature registry's declaration half (core/SPECS.md § AD-14): every feature is declared, answered, and inside the closed sets its columns may draw from. |
| `test_features_wiring.py` | `names_itself` | T0 the feature registry's honesty half (core/SPECS.md § AD-14): a row claiming a switch must really have one, and throwing the switch must move the observable. |
| `test_flow_loops.py` | — | T0 the flow layer's loop bound (core/flows/CONTEXT.md § Rules that hold for every flow): a step that declares a loop must declare its numeric cap. Zero-token, no network. |
| `test_levels.py` | — | T0/T1 the work→level map and its renderer: which capacity a kind of work gets, written once and rendered into each harness rather than inherited from whatever the parent happened to be running. |
| `test_norms.py` | — | T0 the norms layer (core/SCHEMA-layers.md § Layer: norm): the always-loaded rule block is generated, and generating it is what makes a rule switchable. |
| `test_permissions.py` | — | T0/T1 the permission registry and its renderer: every level is fully declared, and the rendered config is a function of the declaration rather than of whatever the last session clicked. |
| `test_reflow.py` | — | T1 reflow: a join only ever happens mid-sentence, and never crosses something that meant to end. |
<!-- routing:end -->
