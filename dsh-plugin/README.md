# LGD Lab receipt checker — DeepSeek Harness plugin (prototype)

A thin configuration-only DSH bundle that connects the LGD Lab MCP server as
`lgd_lab` tools.

## Tools

| Tool | What it does |
|---|---|
| `lgd_lab_explain` | Four check outcomes, precedence, fixed gate order and boundaries. |
| `lgd_lab_check_receipt` | Evaluate one receipt against one explicit requirement (`ALLOW / REFUSE / NOT EVALUABLE / STALE`) with per-gate details. |
| `lgd_lab_make_request` | Validate input and return a draft Lab test request. It **never submits** or executes it. |

## Install

In DSH: **Plugins → Add plugin**, choose this `dsh-plugin` directory, or install
the bundle with `plugin_manager`. The bundle launches the public prototype via:

```bash
uvx --from git+https://github.com/SynomosAI/lgd-lab@main lgd-lab-mcp
```

`uvx` and network access are required on first use (to fetch the package and its
`cryptography` dependency). The MCP process is local stdio; no server is hosted.

## Boundaries

This is a public prototype, not a certification body, accredited lab or
independent third party. `ALLOW` is only for the stated requirement and is not an
authorisation or release decision. The public demo key proves bytes/authorship,
not truth or authority. External independent validation = 0. Do not use it on
credentials, customer data or production decisions.

For the browser path (no install): <https://synomosai.github.io/lgd-lab/#verify>.
CLI path: `uvx --from git+https://github.com/SynomosAI/lgd-lab lgd-lab demo`.
