# Lab v0 交接页（2026-12-19）

> 一页把 `work/lab-v0-20261219/` 的东西串起来。长详情看链接；这里只给状态、边界和下一步。整件事仍是本地原型，不是上线服务，也不是认证。
>
> **Historical scope note (2026-12-19 Gate 0):** 文中的 50/52 passed 是原始本地工作区（11/12 文件，含 ORB/AITB checkout 与 Docker 工件）的历史观察，不是公共快照 `2b1edaf` 的成绩。当前公共快照 9 文件自包含子集为 38 passed，统一口径见根目录 README 与 CI test-run manifest。

## 先看哪几个

- 入口与文件清单：[README](<../lab-v0/README.md>)
- 报告墙：[wall.html](<../lab-v0/wall.html>)
- 标准审核视角的样例档案：[SynomosAI-open-review-bench.html](<../lab-v0/dossiers/SynomosAI-open-review-bench.html>)
- 九声大使职责：[LAB-NINE-VOICE-AUTONOMY-20261219.md](<./LAB-NINE-VOICE-AUTONOMY-20261219.md>)
- 外部标杆调研：[LAB-COMPETITOR-LANDSCAPE-20261219.md](<./LAB-COMPETITOR-LANDSCAPE-20261219.md>)
- ORB main acceptance 实测：[ORB-ACCEPTANCE-WINDOWS-20261219.md](<./ORB-ACCEPTANCE-WINDOWS-20261219.md>)

## 现在能做什么（都跑了）

- **Receipt**：`lab-receipt.schema.json` + 3 张样例（ORB 1、AITB 2）；`LAB-20261219-0001..0003`，PASS 2 / EXPECTED_RED 1；独立 0、同操作者 3。ORB 外部台账单列：bench 6 / sister 16 / pending 1，不并入自己的样例统计。
- **墙与档案**：`lab-index.json`、`wall.html`、`dossiers/…html`；有 Bench health、外部台账和样例三段，不合成一个分。
- **补救**：`remedies-v0.json`，ORB uc30 的 37 个 reason code，英文/中文文本，带 `has_fixture_reach`（37/37）与 `requires_key`（2 个 STH）。`next_command` 等还没填。
- **请求**：`lab_submit.py` 收 claim、evidence、requested_instrument，可选 `test_design`、`domain_hints`。`REQ-…json` 状态 queued。
- **九声路由**：`nine_voice_lab.py` 读 ORB `ambassadors.json` 快照；基础三席（诺学/诺衡/诺律）+ 领域席（诺康/诺桥/诺声/诺卫/诺丰/诺源）；每席带 duty/may/may_not；lex 命中禁用词会 `blocked`。`seat-protocols.json` 写明每席 trigger/输出/停止。
- **计划**：`lab_plan.py` 用 `lab-catalog.json` 的封闭列表（orb.probe / aitb.demo / aitb.selftest）输出 plan。自由文本 test_design 只记 `recorded_not_executed`，不编译成命令；没登记的 preset 不可执行。`lab_author_ticket.py` 给作者开 6 问工单；`lab_spec_check.py` 可登记 status=proposed 的 spec（仍需审阅，不会自动进 catalog）。
- **执行**：本地 ORB probe → 返回 heading（示例 claim → HUMAN）；AITB demo/selftest → 计数。默认 AITB 只允许 demo/selftest；默认本地 fresh workdir + 30s timeout；带 `--sandbox` 走 Docker 容器。
- **Docker**：`python:3.13-slim`、network none、read-only root、tmpfs /work、uid 65534、cap-drop ALL、no-new-privileges、pids64 / 256m / 1 cpu。容器里 AITB demo 3/3 PASS；selftest 3 个负控 + 1 PASS。`SANDBOX-20261219.md`。
- **安全**：红队修了 `request_id` 路径穿越（要求 `REQ-YYYYMMDD-NNNN`）、claim/evidence 上限、preset 路径、timeout clamp、请求自带的 cwd 被忽略。写 `REDTEAM-20261219.md`。

## 测试状态

12 个测试文件，最近一次完整跑：**52 passed，12.77 秒**（Docker 那几条是慢项）。`lab_digest.py` 额外产出每日手工摘要 `digests/20261219.md`（请求 2、已答 1、待阅 REQ-20261219-0001；最近 ORB health a64b1f4 70/74）。`

## 不能说的

- 不是服务，没有公开入口、账号、队列、配额、SLA。
- 没有独立外部 sample receipt；样例全是 same-operator。ORB 的 6 条外部台账只是从它仓里抄来的台账，不代表我们拿到了自己的一份外部复跑。
- 九席还只是确定性路由和协议，不是九个模型各自独立在线上执行；`test_design` 不能由台子自己编译为测试；Docker 是 pilot，不是 hardened multi-tenant sandbox。
- 不是认证，不对应 ISO/IEC 17025 等认可。

## 复杂测试上的新事实：ORB main 不是 73/73

- 本机 Windows 2026-12-19，clean `d6a2e9a`，preflight 通过：**69 PASS / 4 FAIL / 1 N/A / 74**，exit 1；开 #108 后 main 到 `a64b1f4`（只 record 1 行）重跑仍是 **70 / 4 / 0**。
- Linux 容器（python:3.13.18，git+nodejs+requirements.txt）：**69 / 4 / 1**，同样四个 FAIL。
- 按 issue 提示跑 `pins_fetch.py --fetch` 后 Windows 再跑：**70 / 4 / 0**，四个 FAIL 不变。
- 已开 [ORB #108](https://github.com/SynomosAI/open-review-bench/issues/108) 并跟评；截至本次只有 bot 的 SUBJECT 和我们的 follow-up，没有维护者回复。旧 `acceptance_report.json` 的 73/73 是 `3aeca12`，STATUS 的 73/73 是 `1a452729` + repair branch，不是当前 main。
- 四个 FAIL：own contradictions；two machines agree（independent runner rc=1）；better-claim（依赖前项）；derived files order。

## 下一步（按优先级）

1. 等 ORB #108 的维护者回复，按其结论把健康数据和两个数字分开；如果他们确认 main 红，再成文改口径，不要自己先定责。
2. 找一位真实外部 deployer/test 作者，用我们的 request 格式走一次，拿到第一份真正独立的 receipt/case（多席位、带 test_design）。
3. 把 `test_design` 的“作者 → 登记 test spec → plan”流程做出来（现在有 author-ticket 草稿和候选 catalog；还没有编译器/真正的 spec 登记入口）。
4. 如果要叫公开 lab：先做多租户队列、认证、隔离的严格评审/配额，Docker 只当起点。

## 边界一句话

**能演示的已做；真正的外部使用与独立复评还没有。** 下一分不是再加一个功能，而是拿到 #108 的回复或第一份真实外部 case。


**Public alpha snapshot (2026-12-19):** https://github.com/zhaoxinghua09-cell/lgd-lab — snapshot only, not a service/certification; 36 self-contained snapshot tests passed, 50 in the full original workspace.


## Gate 1 追加（2026-12-20）：receipt 完整性与隐私收口

- [Gate1 历史] 样例 receipt 先加了 `lgd-lab-cjson/1` 摘要和显式 unsigned 状态。**已被 Gate 3 取代**（见文末）：现在是 RFC8785 摘要 + 公开 demo key 的 Ed25519 签名。之前“没有签名器”只适用于 Gate 1 时刻。
- 公开样例中的本地绝对路径与个人主机名已改相对引用/显式 `[redacted local host]`；`lab-v0` 测试会扫描公开 JSON/MD/HTML/TXT。运行时 runner 输出仍是本地工作记录，提交前仍需同样的红线检查。
- 自包含 9-file 测试套件：先 44 passed（Gate 0 的 38 + 6 条 integrity/privacy 负控）；Gate1 44 → +claim_outcome 7=51 → +auto-response 4=55 → +签名/Merkle 测试 4=**85 passed**。**Receipt 的 PASS 不等于 claim 的 ALLOW**：缺证据/低证据等级 NOT EVALUABLE，过期 STALE，篡改 REFUSE。


## Gate 3 追加（2026-12-20）：RFC 8785 + Ed25519 + Merkle receipt log

- `jcs8785.py`（完整 RFC 8785，本地官方向量 6/6）：样例 `canonicalization="RFC8785"`，`payload_sha256` 覆盖除 `integrity` 外的全部顶层字段。
- `receipt_signing.py` / `signers.json` / `keys/lab-demo-20261220.seed`：三份样例外以公开 **demo** 种子签 Ed25519；`sign_receipt.py sign|verify`；`lab_v0.check` 重算并验签。种子公开，**不是身份、信任锚或独立验证**。
- `receipt_log.py` / `receipt-log.json`：3 个叶子的 Merkle root `91d0542c…ced53`，逐 receipt inclusion proof，另有 demo key 签的 checkpoint；改 proof/root/checkpoint 都会被拒。
- **理论边界**：签名与 Merkle proof 只证明“谁签了哪些字节”与有序性；不升 `evidence_level`、不改 independence/verdict。签名的 E2 same-operator 样例对 E3 requirement 仍是 `NOT EVALUABLE`。
- 9-file suite：**85 passed**（`test_lab_v0.py` 29）。


## Gate 4 追加（2026-12-20）：SD-JWT 选择性披露 demo

- `sdjwt_receipt.py` 用 `sd-jwt` 0.10.4 reference implementation 从已签名 receipt 发 SD-JWT，只展示选中的 claim/verdict/evidence_level；锚 field（receipt_id/payload_sha256/key_id）保持可见；`check_verified_against_receipt` 拒“披露值与签名 receipt 不一致”。
- `sdjwt-example.json` 是 demo；不宣称最终标准采纳，没有 holder key binding，SD-JWT 仍由公开 demo key 签，**不是独立验证**。9-file suite **85 passed**。


## Gate 5 追加（2026-12-20）：Reliance Record + precommit + sample audit + witness protocol

- `reliance_record.py`：签名 claim-level 判定（requirement、receipt anchor、四值、gates、next_action）；`reliance-example-allow.json` / `reliance-example-blocked.json`；不是 entitlement。
- `precommitment.py`：执行前 request 的 RFC8785 指纹并签名，改 claim/test_design 后验证失败；时间先后仍需外部锚。没有声称历史 precommit。
- `sample_audit.py` + `sample-audit-example.json`：从签名 receipt-log root 确定性地抽 k 个；状态 selected_not_reviewed，只是计划不是审计结果。
- `witness.py` + `witness-registry.json` + `witness-example-demo.json`：witness statement 演示，key 是本地 demo witness，**不是外部 witness**；真实外部 witness 还没有。
- 9-file suite **85 passed**（`test_lab_v0.py` 55）。


## Gate 6 追加（2026-12-20）：signed withdrawal / supersession

- `lifecycle.py`：签名的 `withdraw` / `supersede` 事件；`state_of` / `apply`；撤回或替代后 ALLOW→STALE，`first_blocking_gate="lifecycle"`，历史不删；REFUSE/NOT EVALUABLE 仍优先；未验证 signer 的撤回权限。
- 9-file suite **85 passed**（`test_lab_v0.py` 55）。未给样例 receipt 应用任何 active event。
- 仍未做：scope matching、dispute/appeal、instrument qualification、较大评测目录、真实外部 witness/adoption。


## Gate 7 追加（2026-12-20）：scope matching + signed dispute

- `claim_outcome` 新增 `scope_match` gate（第 2 顺位）：requirement 的 nested `scope` 必须与 receipt 的对应叶子值完全一致；缺/不符 → NOT EVALUABLE（不是 REFUSE）；有 next_action。reliance 样例已重签并带 scope。完整 gate 顺序：receipt_integrity → scope_match → evidence_level → independence → freshness。
- `dispute.py` + `dispute-example.json`：签名 dispute（target reliance id、challenged gate、counterexample sha256、reason、status=open），`verify` / `open_disputes`；它只是指控，不是 finding，不自动降级；adjudication 响应未实现。
- 9-file suite **85 passed**（`test_lab_v0.py` 55）。仍缺 instrument qualification registry、更大评测目录、真实外部 witness/adoption。


## Gate 8 追加（2026-12-20）：instrument qualification registry

- `instrument_qualification.py`：仅对 AITB selftest 的 **negative_control_sensitivity** 这一窄 scope 签发资格记录；要求 negative_control.required=true、observed>0、FAIL>=observed。样例来自 LAB-20261219-0003（3 个 expected-FAIL 负控，E1）；registry 为 demo registry。
- `verify(record, receipt)` 重算并拒绝改记录/换 receipt；AITB demo 与 ORB receipt 无此资格。**不是一般 instrument 认证，不是独立验证，不证明 truth；仍是 same-operator E1。**
- 9-file suite **85 passed**（`test_lab_v0.py` 55）。仍缺更大评测目录、真实外部 witness/adoption、dispute adjudication。


## Gate 9 追加（2026-12-20）：dispute adjudication / appeal response

- `adjudication.py` + `adjudication-example.json`：签名 adjudication（`upheld` / `rejected`，rationale，decided_at）；`verify`、`latest_for`、`dispute_status`、`apply`。
- 例子是 **rejected**（演示，不是真实裁决）；rejected 保持原 ALLOW；upheld 时 ALLOW/STALE → STALE、first_blocking_gate=`dispute`、next_action=重新评估；历史和 dispute 不删。
- 边界：adjudicator authority 未验证，没有真实外部裁决人。
- 9-file suite **85 passed**（`test_lab_v0.py` 55）。仍缺更大评测目录、真实外部 witness/adoption。


## Gate 10 追加（2026-12-20）：evaluation catalogue 覆盖快照

- `evaluation-catalogue.json`：**coverage map, not capacity claim**。3 个 Lab executable (`orb.probe`,`aitb.demo`,`aitb.selftest`) + 73 个 ORB acceptance station metadata（来自 pinned ORB `a64b1f4`，tested_commit `3aeca12`；只取 id/station/status，未由 Lab 重跑）+ 23 个 ORB gap cards（3 covered/11 analogous/9 out_of_scope） = 99 entries；记录源文件 sha256。
- `catalogue.py` 校验 schema / counts / 唯一 id / source sha；测试抓错误 total 与重复 id。9-file suite **85 passed**（`test_lab_v0.py` 55）。
- 不得说“Lab 能评 99 项”或“73 个新测试”；只有 executable 3 项可跑。
- 仍剩：真实外部 witness/adoption。


## 审计整改 P0 追加（2026-12-20）：全仓 12 文件测试覆盖

- `test-inventory.json`：12 个 test_lab_*.py 都有 profile：snapshot 9 / runner 1 / security 1 / docker 1。
- `record_test_run.py --profile` 生成每个 profile 的 manifest；本地实跑：snapshot 85 + runner 5 + security 5 + docker 4 = **94 passed across 12 files**；之后 snapshot 再跑仍 80（`conftest.py` 清理）。
- tests.yml：snapshot job + profile-tests matrix runner/security/docker；pin ORB a64b1f4 / AITB eec2fd28；pip install -e AITB；`aitb_cli_bridge.py` 提供 CI 的 aitb_run，Docker 不可用则 SKIP。
- 边界：94 是本地全文件结果；不证明生产安全或第三方独立。


## 审计整改 P1（部分）追加（2026-12-20）：signer authority mechanics

- `signers.json` 0.2：identity/key_class/status/valid_from/valid_until/permissions + revision/history。**按 owner 指令**：public demo `lab-demo-20261220` 恢复 active、permissions 全部（仍是 public test key，不是真实身份）；operator `lgd-lab-operator-20261220` 保留为 retired/unused（私钥在 repo 外，不用于签发）。样例 receipt 仍是 demo-signed fixtures，authority 检查按 demo 身份通过，但仍不是独立验证。
- `signer_authority.py`：check_authority / check_object_authority / revoke_signer / rotate_signer；测试 expired/revoked/缺权限/rotation/重复 revoke。Snapshot 85 passed、全部 96 passed。
- 边界：authority 检查是独立层，不是 `receipt_integrity` 的自动全部默认；未在所有签名路径强制；history 还是 registry JSON，不是签名 append-only ledger。


## Self-use 追加（2026-12-20）：我们自己的 AITB selftest 请求

- 自有 Lab test request issue #21（AITB selftest），维护者打 `lab-run`；lab-auto run 50568605741 success，自动回帖 REQ-20261220-0021：exit_code 0、FAIL 3、PASS 1、negative_control_items 3。
- 据此签 `reliance-self-use.json`（REL-20261220-0010）：receipt 0003 + scope + E1 same-operator requirement → ALLOW；verify 与 authority check 通过。这是内部 E1 使用，非独立验证。


## Nine-voice 自动路由修复（2026-12-20）

- 旧状态：九声（9 ambassadors）只被手工 `lab_submit.submit` 调用；lab-auto 的 issue 路径没有调用 → self-use #21 没有 routing 文件。
- 现在 `lab_auto.process_issue` 在跑 instrument 前调用 `nine_voice_lab.route(req)`，写 `route.json`/`route.md` 到 artifact，comment 显示 routed seats + lex gate；lex_gate.blocked 时 **不执行 instrument**。
- roster 9 席：core/ops/medical/itu/w3c/lex/witness/nomos/didaskalos；基础 didaskalos/ops/lex，domain 由规则触发。**只是确定性路由，不是 9 个自主 LLM，也不是批准/签名。**
- snapshot 85，全仓 99 passed。
