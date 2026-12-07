# select
> The picker keyboards: what a scope may be offered, drawn as rows of buttons.
> spec: ../SPECS.md

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | — | **facade** — facade: the picker keyboards: what a scope may be offered, drawn as rows of buttons. |
| `choices.py` | `harness_values`, `model_values`, `groups`, `effort_values`, `preferred` | what a scope may be offered: the backends' declarations, asked per dimension. |
| `keyboard.py` | `per_row`, `cell`, `segment`, `chunk`, `framed` | inline-keyboard primitives: rows of at most four, framed by the panel's controls. |
| `labels.py` | `provider_short`, `model_label` | fit a model id into a button: provider prefix, then compress only if it overflows. |
| `panel.py` | `apply`, `handle_callback` | panel routing: which grid a tap opens, and which scope it writes to. |
| `panelmenu.py` | `root_markup`, `menu_markup`, `values_markup`, `all_button`, `providers_markup` | the panel's states drawn as keyboards: mode row, dimension menu, value pickers. |
<!-- routing:end -->
