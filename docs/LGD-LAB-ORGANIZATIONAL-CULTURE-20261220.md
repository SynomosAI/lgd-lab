# LGD Lab / SynomosAI 组织文化纲领 v0.1

**日期**：2026-12-20（Asia/Shanghai）  
**状态**：owner 草案，待确认；不是法律文本、不是认证、不对外声称已全组织采纳。  
**范围**：LGD Lab（`SynomosAI/lgd-lab`）及其与 SynomosAI 母品牌的关系；可作为 XLGD / LGD / UIBC / AITB / ORB 的共同语言底稿。

> 文化不是墙上的句子，是**没人看着时仍然会做的默认动作**。  
> 对 LGD Lab，这个默认动作是：先说清有什么证据、证据有多强、有效期到哪，再决定能不能依赖。

---

## 0. 一页结论

**母品牌核心（SynomosAI）**

- **Human & AI, Living and Evolving Together.** / 人与 AI，共生共进。
- **Symbiosis · Governance · Co-evolution** / 共生 · 共治 · 共进化。

**LGD Lab 的翻译**

- **Mission**：把评测证据变成可审查的依赖决定（turn evaluation evidence into inspectable reliance decisions）。
- **Vision**：重要 claim 都能指向“跑了什么、谁跑的、覆盖什么、到什么时候”。
- **Promise**：You do not have to trust us first — we show the evidence and the limits.
- **Boundary**：我们是公开原型实验室，不是认证机构、不是认可实验室、不是独立第三方，也不自称领先。

**对应三律**：**有籍 Registered · 有证 Evidenced · 有门禁 Gated**。  
**对应四值**：`ALLOW / REFUSE / NOT EVALUABLE / STALE`；顺序 `REFUSE > NOT EVALUABLE > STALE > ALLOW`。

**一句话文化**：**准确先于好看，边界先于主张，责任先于速度，人可以依赖，但不由 logo 宣布。**

---

## 1. 我们的来处：母品牌与 Lab 的关系

| 层 | 回答的问题 | 文化含义 |
|---|---|---|
| **SynomosAI** | 人类与 AI 为何要长期一起生活、工作？ | **共生**：人不是 AI 的主人，AI 也不是人的工具；**共治**：共同规则、权限、责任、证据；**共进化**：共同学习与迭代 |
| **LGD** | 自治之物如何被治理？ | 凡自治之物，**有籍 · 有证 · 有门禁**；Capability ≠ Authority；注册 ≠ 授权；缺证不判过 |
| **LGD Lab** | 这些原则如何变成可跑的东西？ | 用 receipt、manifest、四值判定、Reliance Record、有效期与撤回，把“可依赖”写成可复核的工件 |

**LGD Lab 是这套哲学的 evidence workbench**：把仪器测清楚、把证据留下、把 claim 的边界写出来。
母品牌讲 **why（为什么共生）**；LGD Lab 讲 **how（怎样有证据地一起做事）**；牌子不能替代证据。

---

## 2. 使命、愿景、承诺

### 使命

**让评测证据可以支持一个可审查的决定，而不是只产出一个更漂亮的分数。**

### 愿景

一个外部团队能不看我们的自我介绍，只看公开证据、命令和限制，就能判断：

- 这是测了什么？
- 谁做的、独立吗、到什么证据等级？
- 覆盖什么 subject / version / scope？
- 现在还能用吗？失效、撤回、被替代了吗？
- 我可以用它支持哪个 claim，不能用它支持哪个 claim？

### 对外承诺（可被检查）

1. 报告不是证词：**把“不能证明什么”与“证明了什么”同屏**。
2. 数值有体温：**带日期、commit、来源和证据等级**。
3. 不确定不是不专业：**写 `NOT EVALUABLE` 比硬判 PASS 更专业**。
4. 过期不是失败：**写 `STALE`，再去重评**。
5. 你可以不用先相信我们：提供本地可跑的命令与公开文件。
6. 我们犯错会改：**保留历史，公开更正，不静默删除**。

---

## 3. 七条价值观（每条都要有可观察的行为）

### 01 · 准确先于好看（Accuracy before shine）

**我们相信**：可核对的限制比漂亮的形容词更值钱；证据不足时，宁可写“未知”。

- 行为：每个数字有 date / commit / source / grade；公开 claim 先过 claim card；发现旧数字错，保留旧文并在新报告更正。
- 反模式：把 `99 tests passed` 写成“可靠”；把 star 数写成 adoption；用“领先/唯一/首创”代替外部对照；为了页面好看删掉 limitation。

### 02 · 在册不等于获准（Registration is not authorization）

**我们相信**：有签、有登记、有组织、有 logo，都不产生权限；**Authority 是单独的一步**。

- 行为：先写 requirement、scope、authorizer 和有效期，再写 outcome；registry 的 `status/validity/permissions` 与授权检查分开；不把 `ALLOW` 说成 entitlement。
- 反模式：有 key 就自称官方；组织号被读成认证；一个 AI 给自己批准；用 “same-operator” 装成独立复核。

### 03 · 独立性要有名字（Independence has a name）

**我们相信**：`E1` 自跑就是自跑；`E3` 必须有一个可点名的外部主体真的复跑；没有名字的“独立验证”不算证据。

- 行为：receipt 的 `independence`、`evidence_level` 必须真实；same-operator 明写；外部 witness 要有链接、时间、checkpoint 范围。
- 反模式：同一 owner 多开几个账号充 independent；AI 算第三方 witness；把“外部朋友看过”写成 independent review；用外部 repo 的 star 数作为背书。

### 04 · 边界是产品的一部分（Limits are part of the product）

**我们相信**：只写优点的报告不是报告；把 scope、有效期、未覆盖项、反例写出来，才配叫 evidence。

- 行为：每份报告至少有 `does not prove / not claimed`；页面显眼写 `not a certification`；issue/PR 提到修复时带回归证据；证据失效就 `STALE`。
- 反模式：只展示 `ALLOW` 不展示 `REFUSE`；把样例数说成采用量；隐藏副作用或反例；过期报告仍引用为 current。

### 05 · 机器执行，人类负责（Machine speed, human authority）

**我们相信**：AI 可以读、跑、草拟、挑错、路由，但不能替人类签字、不能独立当 witness、不能做最终放行。

- 行为：AI 输出带身份/边界；高风险或外部 claim 要 human counter-sign；九声只是 deterministic routing；人可在任何 gate 说 NO。
- 反模式：把生成当确认；用“AI 说 PASS”做 release；让 agent 自评自批；让自动摘要修改 expected/pass mark。

### 06 · 公开可查，隐私先行（Open to inspect, private by default）

**我们相信**：可复核性面向公众；隐私、安全和第三方数据不能拿来做展示燃料。

- 行为：公开证据、代码、manifest 和 local verifier；不收集追踪 cookie；不在 issue 里贴秘密；只用公开证据做 receipt；看不到就说看不到。
- 反模式：为了可复现上传私人数据；把内部截图/路径发到报告；用分析追踪器；在公开页面写“已审计”但没有链接。

### 07 · 可争、可改、可复用（Contested, revisable, reusable）

**我们相信**：共识不是证据；把反对、撤回、替代、重评都留在记录里，才是真可靠。

- 行为：dispute / adjudication、withdraw / supersede、版本化和 ledger 都在；反对意见进入决策记录；有 `valid_until` 与 re-evaluation；可以引用，不要求同意。
- 反模式：删掉反对评论；静默改旧 receipt；把“已经决定”当“永远正确”；把 disagreement 当作不忠诚。

---

## 4. 角色、责任与分权

我们很小，但不把“人少”当跳过角色的理由。**同一个人可以兼任多个角色，但必须披露；同一个人不能提供“独立性”。**

| 角色 | 负责 | 不能做什么 |
|---|---|---|
| **Claim owner** | 写可判定的 claim、what would count as support | 用模糊话绕过 requirement；改 expected 以得到 PASS |
| **Instrument owner** | 维护 preset、负控、边界 | 只报绿不报红；把 selftest expected-FAIL 写成 normal FAIL |
| **Operator / issuer** | 真跑、记录环境、签 receipt | 不披露 same-operator；删不利运行；声称自己 independent |
| **Gate / reliance owner** | 写 requirement 与依赖决定，保留 first blocking gate | 把 ALLOW 写成授权；无 evidence 就放行；静默改规则 |
| **Reviewer / witness** | 外部人独立复跑、签名、指出限制 | 无证据帮盖“已审核”；不做独立却挂名 |
| **AI assistant** | 查阅、跑测、总结、初稿、路由、挑错 | 代表人类签字；当 third-party witness；改 expected；做最终放行 |

**决策三条底线：**

1. `must` 的 evidence 或 gate 缺失 → `NOT EVALUABLE`，不是默认通过。
2. 必须被人的责任链确认（外部 claim / release / 公开声明），AI 起草只是草稿。
3. 负责最终放行的人必须能被认出；**anonymous "system" is not responsibility**.

---

## 5. 不可越过的红线（Culture red lines）

1. **不伪造**：不编造运行、日期、来源、证据等级、独立 reviewer 或 witness。
2. **不冒充**：不是认证机构、不是认可实验室、不是注册法律实体；没做就说没做。
3. **不洗白**：测试数、star 数、PR 数不能代替外部采用；组织号不能代替 accreditation。
4. **不偷独立**：same-operator 不写 E3；AI 不算第三方；同一 owner 多账号不制造独立。
5. **不删历史**：撤回/替代保留旧记录；纠错用更正/新增，不静默重写。
6. **不把 ALLOW 当授权**：check outcome 不是 entitlement、不是 release decision。
7. **不拿隐私换展示**：不贴秘密、客户数据或未授权材料。
8. **不用绝对词偷跑**：没有外部对照，不写 "leading / only / first / best"。
9. **不拿 AI 背责**：AI 可以做事，不承担“人类签字”的责任。

---

## 6. 仪式与工件（把文化变成重复动作）

| 节奏 | 仪式 / 工件 | 产出 |
|---|---|---|
| 每个公开 claim 前 | **Claim card**：claim / evidence / grade / scope / valid_until / `does not prove` | 一处公开可查的 claim 与 limitation |
| 每个 PR | Evidence + regression；改规则就改 tests；改数字就回读 source | 可复查 diff 与 manifest |
| 每次错误 / 事故后 48h | **Blameless correction**：发生了什么 → 为什么 → 改了什么 gate → 谁复跑 | public correction + new test/record |
| 每周（团队 >1 时） | **Evidence clinic / decision review**：这周放过的 gate 有没有新证据？ | 决策记录、反例、待复评 |
| 每月 | **Validity & signer sweep**：过期项、key/status、待办 dispute | stale / revoke / rotate 清单 |
| 每季度 | **Red team day**：攻击自己的数字和 gate；找“假绿” | 负控结果、修补、公开教训 |
| 新成员 7 天内 | 读 4 件：README / lab-v0 README / Culture / LGD-LENS；跑 snapshot；写第一张 claim card | onboarding record；提问日志 |
| 持续 | **Decision log**：决策、依据、反方、有效期；决定可被再次挑战 | 可追溯的治理记忆 |
| 持续 | **Recognition**：奖励抓到假绿、正确 `NOT EVALUABLE`、公开纠错的人 | “good refusal” case wall |

> 如果一条价值观没有对应的 gate / test / artifact / 会议动作，它只是口号，不能算文化。

---

## 7. 新成员（含 AI 协作者）第一周

- Day 1：读 `README`、`lab-v0/README.md`、`docs/LGD-LAB-ORGANIZATIONAL-CULTURE-20261220.md`、`docs/LGD-LENS.md`。
- Day 2：跑 `python -m pytest lab-v0/test_lab_v0.py -q`；读一份 manifest：知道 99 个测试不等于可靠。
- Day 3：写一张 claim card；再写一张 `does not prove` 清单。
- Day 4：在 issue / report 里找一处“缺少 source / scope / validity”的地方，提一个可执行修改。
- Day 5：交第一个 PR；至少包含一行边界说明；不允许只写“我们更好了”。
- 任何一天：如果不知道怎么判，就写 `NOT EVALUABLE` 并写明缺什么；这比硬猜是合格行为。

**给 AI 协作者的话**：你可以生成、定位、复核和挑战；你不能“成为人类”。不要用你的流畅度换取别人的责任；遇到缺证，直说缺证。

---

## 8. 我们怎样知道自己有没有文化（指标，不是 scoreboard）

**核心健康信号（目标）**

- 公开 claim 有 date / commit / source / grade / limitation：**100%**（30 天内）。
- 公开报告带 “does not prove” / `not claimed`：**100%**。
- 过期证据在到期后 7 天内被 `STALE` 标记或重评：**目标 >90%**。
- 所有更正都有公开历史、对应测试或 gate：**100%**。
- 独立外部 reviewer / witness：**目前 0，90 天内争取 ≥1**（拿不到就记录失败，不造假）。
- `ALLOW` 被当授权使用的次数：**0**。

**反对指标（不拿它们当质量）**

- 测试总数、PR 数、star 数、ALLOW 数量、发布篇数、模型速度。
- “团队看起来多忙”。忙碌不是证据；漂亮也不是。

**季度复盘三问**

1. 哪一条价值观上周只是标语、没有行为证据？
2. 哪一个 gate 曾差点静默通过？为什么被/没被拦住？
3. 哪个错误被公开纠正并留下防回归？谁因此被奖励？

---

## 9. 30 / 60 / 90 天把文化落地

### 0–30 天：Adopt（采纳与可见）

- [ ] Owner 确认 v0.1；在 README / 站点 footer 放 `Culture` 链接。
- [ ] 新增 PR template / claim card 模板：一个 claim、一个 limitation、一个验证入口。
- [ ] 做一次内部 red-team：检查站点/README 是否有未配来源的数字或“领先/唯一”类词。
- [ ] 记录本条文化约定的 owner / effective date / next review date。
- [ ] 新成员（含 AI）按第一周路径走一遍。

### 31–60 天：Embed（写进日常默认）

- [ ] `CONTRIBUTING.md`：claim、证据、review、dispute、撤回、利益冲突披露。
- [ ] 每周 Evidence clinic（20 分钟）；决策记录可公开的公开。
- [ ] 开始月度 validity / signer sweep；到期项处理公开。
- [ ] 找 1 位真实外部 reviewer / witness 试跑并公开发起；失败也记录。
- [ ] 把“good refusal”纳入回顾（不设 ALLOW 配额）。

### 61–90 天：Prove（外部可检验）

- [ ] 发布第一份 **transparency / culture report**：做到了什么、没做到什么、数字与限制。
- [ ] 至少 1 条外部复跑或外部见证（没有就写 NOT EVALUABLE，并写原因）。
- [ ] 复核品牌与法律口径：SynomosAI / LGD 名称、商标、实体问题交 owner 决定。
- [ ] 对文化 v0.1 修订到 v0.2，记录 changelog。
- [ ] 回看红线：是否任何一条被绕过？若没有，指出防它的 gate。

---

## 10. 待 owner 决定的问题（不要把“还没决定”写成已定）

1. 组织法律形态：当前是项目/生态，不把 SynomosAI 说成注册实体；是否、何时申请法人或商标？
2. 成员规则：怎样加入、谁可以代表对外说话、退出/除名流程。
3. 利益冲突：外部 reviewer/witness 的报酬、关系披露标准。
4. 代码与文档许可：代码许可、理论文本版权与引用口径分别是什么。
5. Signer 与 key：public demo key 什么时候换成真实 operator key；谁持有、谁备份、谁可以吊销。
6. 独立性的下一步：目标外部 witness 是谁；没有外部见证时的对外措辞。
7. 语言：站点默认英文；中文 handover 仍是入口；内部记录可中英混写。

---

## 11. 文化不是法律/认证

- SynomosAI / LGD 不是注册法律实体、未经认证或认可（截至 2026-12-16 的内部口径；如改变，以 owner 的正式记录为准）。
- 本文是组织文化草案，不是合同、不是认证标准，也不对任何第三方产生义务。
- LGD 是 **Lifecycle Governance Doctrine / 全程治理论**；我们用它作视角，不冒充 IETF/ITU 等标准术语，不宣称被采纳。

---

**Owner 签名位（待签）**：____________________　**日期**：____________  
**下一版复审**：2027-03-20（90 天）
