# 模板（2026-12-20）

## A0. 测试结果回帖 · 表格版（复制即用）

| | |
|---|---|
| **What I ran** | `tests/test_auditability_examples.py` @ `w3c-cg/ai-agent-protocol` `8427202d28` |
| **Command** | `python -m unittest test_auditability_examples -v` |
| **Observed** | `Ran 14 tests in 0.002s — OK` (exit 0) |
| **Shows** | the four result classes; negative vectors (tampered, out of scope, replayed, malformed) reject |
| **Does not show** | my own run, same-operator (E1); not an independent verdict |
| **Re-run it** | [PR #54](https://github.com/w3c-cg/ai-agent-protocol/pull/54) · lab: https://github.com/SynomosAI/lgd-lab |

空模板：

```
| | |
|---|---|
| **What I ran** | `<file>` @ `<owner/repo>` `<commit>` |
| **Command** | `<一行命令>` |
| **Observed** | `<它真正打印的末行>` (exit 0) |
| **Shows** | <一句话> |
| **Does not show** | my own run, same-operator (E1); not an independent verdict |
| **Re-run it** | <链接> · lab: https://github.com/SynomosAI/lgd-lab |
```

用表的好处：左边标签一列对齐，扫一眼就知道哪行是边界；GitHub 会渲染成真正的表格。
规矩不变——`Observed` 原样抄、`Does not show` 不删、lab 链接固定带。

## A. 测试结果回帖 · 六行卡

复制后把 `<>` 里的填上，其余照排。

```
**What I ran** — `<file>` @ `<owner/repo>` `<commit>`
**Command** — `<一行命令>`
**Observed** — `<它真正打印的末行>` (exit 0)

**Shows** — <一句话：这次跑出来的是什么>
**Does not show** — my own run, same-operator (E1); not an independent verdict
**Re-run it** — <文件或评论链接> · lab: https://github.com/SynomosAI/lgd-lab
```

填法：
- `What I ran`：文件名 + 仓 + commit。文件没改就说没改，有 sha256 就贴。
- `Command`：别人能照敲的一行。
- `Observed`：原样抄输出，不要改写数字；跑挂了就写挂了。
- `Shows`：一句，具体。不要写「效果很好」。
- `Does not show`：**别删**。same-operator = E1，不是独立判决，不是认证。
- `Re-run it`：文件或评论链接；**lab 链接固定带**。

### 填好的样子

```
**What I ran** — `tests/test_auditability_examples.py` @ `w3c-cg/ai-agent-protocol` `8427202d28`
**Command** — `python -m unittest test_auditability_examples -v`
**Observed** — `Ran 14 tests in 0.002s — OK` (exit 0)

**Shows** — the four result classes are success / partial_success / failure / unknown; the negative
vectors (tampered, out of scope, replayed, malformed) reject.
**Does not show** — my own run, same-operator (E1); not an independent verdict
**Re-run it** — https://github.com/w3c-cg/ai-agent-protocol/pull/54 · lab: https://github.com/SynomosAI/lgd-lab
```

```
**What I ran** — `test-vectors/scitt-rfc9162` (5 vectors) @ `ietf-wg-scitt/examples` `a00df013f9`
**Command** — `merkle_receipt.verify_inclusion(leaf, index, size, path, root_true)`
**Observed** — 5/5 agree: 2 VALID → True, 3 invalid → False

**Shows** — our verifier and these vectors agree on both acceptance and rejection.
**Does not show** — my own run, same-operator (E1); not an independent verdict
**Re-run it** — https://github.com/ietf-wg-scitt/examples/pull/6 · lab: https://github.com/SynomosAI/lgd-lab
```

---

## B. README 里「我们这组不一样」 · 块模板

```
## What is different about this set

- **Four outcomes, in a fixed precedence** — ALLOW / REFUSE / NOT EVALUABLE / STALE. A missing observation is
  not a pass.
- **Per-gate record** — `gate_results` lists every gate in order (PASS / FAIL / NOT_EVALUATED) and
  `first_blocking_gate` names the gate that decided. A gate after the first non-PASS is NOT_EVALUATED, not a
  second rejection.
- **A validity window** — `evaluated_at`, `policy_time`, `valid_until`, `as_of`; `as_of > valid_until` → STALE.
- **Negative control first** — the checker has to be able to fail before its PASS means anything.

This is the lab's own example set (alpha; not a certification; no third party has validated it):
https://github.com/SynomosAI/lgd-lab
```

写这一块的规矩：每条一句；**不写形容词的**；没做到的（外部验证、认证）写在最后一行，别藏。

---

## C. 开头/结尾两句

```
**A mismatch is a finding.** If your checker disagrees with any expected value, open an issue —
agreement on rejection counts as much as agreement on acceptance.

**Reproducible.** `gen_expected.py` regenerates the expected files; `SHA256SUMS` pins every file
(`sha256sum -c SHA256SUMS`), and `manifest.json` carries the same hashes.
```
