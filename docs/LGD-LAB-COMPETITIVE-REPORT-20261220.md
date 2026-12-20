# LGD Lab 报告 v2：把“准确”与“信息丰富”做成可检查的格式

**日期**：2026-12-20（Asia/Shanghai）  
**基线**：lgd-lab main `40242ac` + 本页回归测试；snapshot 85 / 全仓 12 文件 99 passed；公开仓库 1 star、0 fork、1 contributor。  
**定位**：这是对 12-19/12-20 竞品稿的**增量更新**，不是宣称我们已成为领先产品。文中把“已核 / 公开自述 / 未核”分开；没有一手核过的，不写成事实。

---

## 0. 结论先行（给忙的读者）

1. **能优化的不是“把话说得更满”，而是“把每句话的来源、等级、边界放在旁边”。** 权威感来自可复核，不来自形容词。
2. **我们最可能的最大增值，在“判定/依赖层”，不在签名或 Merkle 机制本身。** Ed25519、离线验签、Merkle、透明日志、选择披露，外部已有成熟度高于我们的项目；`proofbundle` 甚至已有 decision 与 outcome receipt。我们不能再说“没人做 signed AI eval receipt”。
3. **LGD 的候选差异是一个可复算的依赖决策层**：证据等级/独立性 × 有效期 × scope → 四值（ALLOW / REFUSE / NOT EVALUABLE / STALE）→ first_blocking_gate → 撤回/替代/争议；以及“先证明仪器会红”的负控资格。这些已经把 `claim_outcome`、reliance record、qualification、lifecycle 做成可运行样例，但仍只是**内部 E1**。
4. **最大差距仍然是“别人真的用起来了”。** AI Verify 的沙盒有 30+ 应用、14 行业、12 地区，并 accredited 了 5 家 testing firm；AILuminate 有 27 个 system 的公开结果；TRACE 已有 1 个 outside witness 与外部 mirrors。LGD 是 0 外部采用、0 独立第三方、主动使用仅内部 issue #21。
5. **所以对外报告应该这样说**：`LGD is a prototype emphasis on reliance-level decisions over signed evaluation evidence`；**不应说**“断崖式领先”“唯一”“首创”“独立验证”。

---

## 1. 怎样让报告更“准确”：证据格式

建议每个重要数字都带四件套：**claim（短句）→ source（链接/API/命令）→ retrieval（抓取方式/时间）→ limit（它不能证明什么）**。

### 1.1 三级可信度标签（本报告使用）

| 标签 | 含义 | 例 |
|---|---|---|
| **A · 一手已核** | 我们本轮读取了官方页面/API/仓库/运行输出，且记录时间/版本 | GitHub repo view：Inspect 3581 stars、1136 forks（2026-12-20）；TRACE 页面直接抓取 |
| **B · 官方自述/检索摘要** | 来源是官方页或官方新闻稿，但本轮没有拿到全文/没复跑 | AI Verify 官方页 snippet：30/14/12；MLCommons 官方页被 Cloudflare 403，用官方搜索摘要 |
| **C · 待核线索** | 只有标题/摘要/二手引用，未读全文，不能用于强结论 | ReceiptBench 等研究稿；IETF 新草案未核全文 |

### 1.2 报告里必须分清的 6 个状态

1. **implemented**：代码/测试在，不等于外部用过；
2. **tested locally**：有本地实跑，当前 99 个测试；
3. **used internally**：self-use issue #21 的 request→response→reliance record；
4. **externally adopted**：目前 = 0（自述/样例不算）；
5. **independently verified**：目前 = 0（我们的自测不是独立）；
6. **audited / certified**：目前 = 无。

这六行比一句“我们已实现...”信息量大，也不夸大。

### 1.3 建议的“Claim Card”（每份对外报告先放 6–10 张）

范例（可直接照抄进摘要）：

| Claim | 证据 | 级别 | 不能证明 |
|---|---|---|---|
| 全仓 12 个测试文件全部被 CI 执行，99 passed | manifest + CI run（40242ac push） | A（本地/CI） | 不证明测试覆盖了真实部署 |
| nine voices 在自动路径路由 | issue #21 自动回帖：didaskalos, ops, lex；route.json | A（运行输出） | 不是 9 个自主 LLM，不是评审完成/批准 |
| 4 个值可判 | `claim_outcome` 测试（ALLOW/REFUSE/NOT EVALUABLE/STALE） | A（原型测试） | 不证明真实世界判定准确率 |
| 1 次内部 self-use | issue #21 → REQ-20261220-0021 → REL-20261220-0010 ALLOW | A（内部 E1） | 不是独立、不是 E3、不是 certification |
| 外部真实采用 | 目前未见 | — | 不能写“已被采用” |
| demo key 是正式签发身份 | 否，seed 公开的 `public_demo` | A（代码） | 签名 ≠ 身份/授权；现在只是原型签发 |

> 写作规则：**每个“We are the first / only / leading”都必须配一条真实的外部对照，否则删。** 没有证据的比较级是负资产。

---

## 2. 竞品全景（2026-12-20 检索）

### 2.1 直接相邻的大生态（执行框架 / 测试组织 / 基准平台）

| 对象 | 已核事实（来源） | 它给市场什么 | 与 LGD 的关系 |
|---|---|---|---|
| **UK AISI Inspect** | GitHub `UKGovernmentBEIS/inspect_ai`：2023-11-14 建，**3581 stars / 1136 forks**，2026-12-20 仍更新；官方自述 **200+ pre-built evals**（README 检索摘要） | 大规模、可组合的 LLM eval 执行框架与 eval 资产 | 我们无同等 eval 生态。我们不是执行框架竞争者；若接它，可做其 receipt/依赖层的补充 |
| **AI Verify Foundation / IMDA** | 官方 **Global AI Assurance Sandbox** 页面：**30 Applications / 14 Industries / 12 Geographies**；AIVF Wrapped 2026（12-17）：**30+ GenAI/agentic apps、14 sectors、12 geographies、13 new case studies**；2026-10-14 启动 **AI TAP**，首 5 家获认证：AIDX Tech、Knovel Engineering、PwC Singapore、Resaro、Vulcan（**validation 1 year**）；新闻稿称 Assurance Exchange 300+ parties | 真实配对、行业采用、测试者组织、认证制度；最强的是**采用与制度** | 我们 0 外部采用；不能比采用。借鉴：公开 case、明确 1 年有效期（我们对 validity 的强调是对的） |
| **MLCommons AILuminate / Candela** | 2026-10-29 官方发布：Safety **1.2.1**、Jailbreak **1.1**，启动 Candela，**27 systems** 公开结果；2026-11-25 官方转向 Jailbreak **1.3** 并公布 official results（1.1 的 bug 修复、版本对齐） | 标准化风险基准、固定标尺、公共结果、按需服务 | 我们只有 3 条样例 eval；不能比规模/分布。可借鉴其“公开方法+版本升级+结果集”的透明度 |
| **NIST AI RMF / EU AI Act / ISO** | 规范/政策，不是产品 | 告诉市场“你需要记录、测试、复核、问责” | 我们的 LGD 词汇是**我们的分析口径**，不冒充这些标准术语；可给它们做可跑层 |

### 2.2 最像“signed receipt / 证据基础设施”的对手

| 对象 | 已核事实 | 强项 | 我们应该承认 |
|---|---|---|---|
| **proofbundle** | PyPI **7.0.0**（2026-12-11），57 releases；GitHub **3 stars / 4 forks**（2026-07-01 创建）。7.0.0 自述：“Portable evidence for AI work, verifiable offline. Integrity, not truth”；核心：signed receipts + **Merkle inclusion proofs**；evaluation receipts bind metrics, thresholds, provenance, commitments；selective disclosure；**decision receipts** record a verdict over named evidence；outcome receipts；witness cosignatures（ML-DSA-44）、RFC 3161/OpenTimestamps 可接；明确说自己**不是** hosted transparency service / in-toto client / TEE / compliance product by itself | 离线核验产品、格式深度、互操作、打包/插件（Claude Code、Codex）、成熟发布流水线 | **比我们成熟得多**；已有 decision/outcome receipts，所以“有判定/回执”不是我们独有。我们可竞争的是“四值+first gate+证据等级+生命周期”的可复算语义，而不是“receipt”本身 |
| **assay-ai** | PyPI 最新 1.23.0（2026-05-08），37 releases；GitHub 3 stars；自述：tamper-evident audit trails，签名 evidence pack 第三方离线验，区分 **Integrity PASS/FAIL** 与 **Claims PASS/FAIL**，“honest failure”保留；CI gate、MCP、key rotate/revoke | 证据包的完整性/声明分离、CI gate、密钥轮换/吊销 | 它承认“完整性 ≠ 计算正确”；也做了 key lifecycle。我们的 authority 尚不是自动全路径、没有真实 operator key；不能称更完整 |
| **TRACE Registry / AgenTrust** | 直接抓取 registry 页：**3 published entries、2 signed checkpoints、trace-verify 0.4.3、1 outside witness receipt、2 registered external mirrors**；第一条 checkpoint 2026-09-01；第 3 条是首条**外部生产者的真实 run**（Bernstein 3.20.0）；页面明确写：**checkpoint 1 的 witness 有，checkpoint 2 无**；它公开列出“这个不能证明什么” | **真实外部 witness、外部 mirror、append-only log**、离线 verifier；这是 **比我们强的硬证据** | 我们不能说“外部见证没人做”。我们 0 外部 witness/0 mirror，应把 TRACE 当标杆，先完成一个外部 cosign 试点 |
| **Evidence Integrity for AI Evaluations (Zenodo 6.4.0, 2026-10-29)** | 记录描述 proofbundle 6.4.0；核心句（摘要）：“receipt 只证明签名数据的完整性，不证明数值为真、签发者诚实、评测设计好、底层计算正确”；列出 limitations | 把“边界声明”写成正文；有可引用的技术注记 | 我们报告应引这个“attested / not-attested”式分列；不要把“有证”写成“真” |
| **IETF AIVS / inference receipt / decision receipt drafts** | 仅检索摘要/往轮线索：AIVS（draft-stone-aivs-00）便携自验归档；还有 draft-gruszka-audit-decision-receipts-14 等；**本轮未读全文** | 标准方向、术语正在形成 | 不能假装标准采纳；只做观察，别引用未核条款做背书 |
| **ReceiptBench / Benchmarks-as-Contracts / Receipt-Chained Evaluation** | Zenodo 研究稿（2026-02 至 2026-11），摘要：typed receipts / receiptboard / pre-registered / closure-contestability；**本轮仅搜索摘要，未读全文**（C） | 说明“测评分→typed receipts”是活跃研究方向 | 不能写“只有我们把评分变回执”；需进一步读全文再比对 |

**引用时的一个小纠正：** 12-20 初稿中把 proofbundle 的 SD-JWT/pre-registration 等列作完整 feature 列表；7.0.0 的 PyPI 描述本轮用关键词检索未见到这些词，不能再不加限定沿用。新报告只引用 7.0.0 描述中明确出现的功能，或写“早期文档还提到（版本待核）”。

### 2.3 与我们最近的“真实使用”对照

| 指标（2026-12-20） | LGD Lab | 竞品 |
|---|---|---|
| 外部采用 | 0 | AI Verify Sandbox 30+ apps；AILuminate 27 systems |
| 外部独立 witness | 0 | TRACE 1 个 outside witness receipt（仅 checkpoint 1） |
| 外部 mirror | 0 | TRACE 2 registered mirrors |
| 外部 accredited testers | 0 | AI Verify AI TAP 5 家，认证 1 年 |
| 公开 eval 规模 | 3 样例 receipts | Inspect 200+ evals；AILuminate 27 systems |
| 真实 operator key | 无（owner 选 public demo；operator key retired） | 不能据此说对手“身份强”；但至少 AI Verify 有具名 accredited firms |
| 外部贡献/PR | 0 forks/1 contributor | Inspect 1136 forks；AI Verify 多机构 |
| 我们自己的使用 | 1 次 internal self-use（issue #21） | 数万级企业/benchmark 使用（见上） |

> 这张表最重要：**把差距放在第一屏**。信息丰富不是把优势吹大，而是让读者一张表看全“我们在哪、别人在哪”。

---

## 3. LGD 的“最大增值”应该怎样写成可检验的假设

### 3.1 候选差异（不是既成事实）

1. **从“签名了这份结果”到“这个结论能否被依赖”**
   - 现有 receipt 生态主要证明完整性、来源、披露；proofbundle 已有带 verdict 的 decision receipt。
   - LGD 要做的是 **decision 的可复算依据**：`evidence level`, `independent`, `scope`, `as_of/valid_until`, `first_blocking_gate`；四值有优先级；`unknown` 不是 PASS。要看的是**判定纪律**，不是多加一个字段。
2. **三律落为字段**：有籍 / 有证 / 有门禁 → registry、evidence、gate；特别 **注册 ≠ 授权**、**能做什么 ≠ 被允许做什么**。这是 LGD 视角，不是标准术语。
3. **负控资格**：AITB 自测有 **3 个 expected-FAIL**，我们实证记录它为 3。先证明“检查器会红”，才准它证明别人绿。
4. **有效期与生命周期**：`valid_until` 到 → STALE；withdraw/supersede 不覆盖旧记录；scope/dispute/adjudication 是单独对象；这是“有证”之后的时间维度。
5. **可携带的判定链**：claim outcome → reliance record → audit/witness。我们把“可依赖声明”签出来，而不是只写一条测评分数。

### 3.2 对外一页摘要（建议骨架，控制在 1 页）

> **LGD Lab is a prototype for reliance-level decisions over signed AI-evaluation evidence.**
> It separates *what was run* (measurement evidence) from *whether a claim may be relied on now* (four outcomes with evidence grade, scope and validity). It also treats instrument qualification as evidence: the AITB selftest is expected to fail its negative controls, and that is recorded.
> **What it is not:** not a certification service, not an independent auditor, not a large eval framework, and not yet externally adopted. Signatures use a public demo key and we do not claim a verified identity.
> **Evidence:** 85 snapshot / 99 all-file tests; CI/sonar green; one internal self-use request (#21) with response + signed reliance record (E1, same-operator only).
> **Where we aim to add value:** four-outcome reliance, evidence/independence grading, validity/withdrawal, negative-control first. We will earn the “leading” claim only after external use (E3/E4), not before.

### 3.3 不能写或必须改写的句子

| 不要写 | 改成 |
|---|---|
| “全球首个 / 唯一 / 断崖领先” | “当前公开检索中，我们的重点是把 … 做成可判定层；尚无独立验证证明领先” |
| “独立验证通过” | “same-operator E1 自跑通过；独立第三方 = 0” |
| “已通过安全审计/合规认证” | “暂未做；没有认证” |
| “九声大使会评审/批准” | “确定性路由；不是 LLM 评审；不批准” |
| “签名证明评测真实” | “签名证明字节完整性；不证明数值真、计算正确或评测设计” |
| “已支持任意 benchmark / 任意命令” | “allowlisted AITB demo/selftest 与 ORB probe；其余不执行” |
| “有 99 条 catalogue” | “3 个当前样例 + catalogue coverage；不能把 catalogue 当已执行” |

---

## 4. 报告模板（可直接套用）

```
标题：X（日期）+ main SHA + 一句话结论
0. 摘要：3 bullets（主张 / 证据 / 边界）
1. 可复核数字：指标 | 数值 | 证据 | 级别 A/B/C | 不能证明
2. 竞品对照：对象 | 公开事实 | 来源日期 | 比我们强在哪 | 不如我们/未定
3. 我方最大增值：2–4 个可检验假设；每项有反例/未验证点
4. 别人怎么比我们强（至少 3 条）
5. 未来 30/60/90 天可证伪的里程碑
6. 来源与访问方式（API/URL、日期、抓取限制）
附录：claim cards + raw artifacts
```

**准确的 4 条检查：**
- 任何数字后面能找到日期 + commit + URL/命令；
- 对比类说法有外部对象，否则删除；
- “未核 / 403 / 摘要级”写出来，不装作读过全文；
- 更新报告时保留旧版本并标记 superseded，不静默改旧事实。

---

## 5. 主要来源（2026-12-20 访问/检索）

1. UK AISI Inspect GitHub：https://github.com/UKGovernmentBEIS/inspect_ai （GitHub API 字段：stars 3581、forks 1136、created 2023-11-14；README 摘要“200+ pre-built evaluations”）
2. AI Verify Foundation：https://aiverifyfoundation.sg/ai-assurance/sandbox/ （30 / 14 / 12）；https://aiverifyfoundation.sg/events/aivf-wrapped-2026-the-year-of-agentic-ai/ （30+ apps、13 case studies）；IMDA/SGPC PR：AI TAP 5 家、认证 1 年（https://www.imda.gov.sg/resources/press-releases-factsheets-and-speeches/new-initiatives-to-strengthen-ai-safety-and-resilience）
3. MLCommons AILuminate 官方：https://mlcommons.org/2026/10/ailuminate-safety-1-2-1-and-jailbreak-1-1/ （27 systems、1.2.1/1.1、Candela）；https://mlcommons.org/2026/11/ailuminate-jailbreak-2026-official-results/ （1.3/1.1 bug fix）
4. proofbundle：https://pypi.org/pypi/proofbundle/json （7.0.0、57 releases、描述原文）；https://github.com/b7n0de/proofbundle （3 stars/4 forks）
5. assay-ai：https://pypi.org/pypi/assay-ai/json ；https://github.com/Haserjian/assay
6. TRACE Registry：http://agentrust-io.com/registry/ （直接抓取页面，原文含 3 entries、2 checkpoints、1 witness、两 mirrors；计数截至其 registry commit ba566ed, 2026-10-06）
7. Evidence Integrity for AI Evaluations：https://zenodo.org/records/23758759 （v6.4.0, 2026-10-29；摘要/记录页）
8. ReceiptBench：https://zenodo.org/records/18661829 （仅摘要，未读全文）
9. LGD Lab 当前证据：main 40242ac；snapshot 85 / all 99；issue #21 run 50569598141；PR #23 `nine-voice` route；自测 manifests `reports/LGD-LAB-NINEVOICE-*-MANIFEST-ad97d56-20261220.json`
10. 内部前置调研（2026-12-15/16，WeKnora 公司机备料库）：`竞品调研三线对照_内部稿_20261215.md`、`竞品全景调研与我方补齐对照_20261216.md`、`competitor-gap-v6.md`

**检索限制**：MLCommons 官方页面直接 fetch 返回 403（Cloudflare），数值来自官方搜索结果 snippet；AI Verify 页面内容来自官方页面/官方新闻稿的检索摘要（requests 取页不稳定）；ReceiptBench 等仅为摘要。上述都标 B/C，不写成 A。
