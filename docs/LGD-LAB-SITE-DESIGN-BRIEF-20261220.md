# LGD Lab 公共展示站：展示方式调研与信息架构（2026-12-20）

> 问题不是“把功能列全”，而是让第一次来的人在 30 秒内回答三个问题：**这是什么？凭什么信？我能怎么用？**
> 本页把 `site/index.html` 当作一份公开产品说明：优势必须和边界同屏，数字必须带日期，入口必须可操作。

## 1. 先定读者与任务

| 读者 | 来时的问题 | 页面应该给什么 |
|---|---|---|
| 新访客（30 秒） | “LGD Lab 是做什么的？” | 一句承诺 + 一句不是什么 + 当前真实数字 |
| 潜在使用者（2 分钟） | “我能拿它做什么？” | 四值交互演示 + 三步试用入口 + 本机命令 |
| 审阅者 / 质疑者 | “这凭什么是真的？” | claim card、来源分级、已知边界、原始报告链接 |
| 合作者 | “你们缺什么？” | 外部独立=0、真实采用=0、未收的口子直接写 |

## 2. 调研到的好展示方式

| 参考 | 观察到什么 | 我们借什么 | 我们不借什么 |
|---|---|---|---|
| [TRACE Registry](http://agentrust-io.com/registry/)（直接读页） | 首页用 **Plain-English glossary**；把 **“what this does not prove”** 放到 verify 旁边；给出已发布 entry / checkpoint / witness / mirror 的**计数**并标注统计日期；先承认“key 由谁控制、有没有被 give different histories”才是难点 | 先讲人话；边界与验证同屏；计数要带日期与范围；有“checkpoint 1 有 witness、checkpoint 2 没有”这种精确说明 | 不把我们没有的外部 witness / mirror 写出来；不用“透明”当形容词 |
| [AgenTrust 首页](http://agentrust-io.com/) + [TRACE limitations](http://trace.agentrust-io.com/LIMITATIONS/) | 用“四个问题，各有陌生人可查的证据”组织内容；“Signed receipt — What this proves, and what it does not.”；limitations 是独立页面 | 用问题组织首页；写 `proves / does not prove`；展示 limitation 导航 | 不写“没有问题”；不把签名等同事实 |
| [AI Verify / IMDA Sandbox](https://aiverifyfoundation.sg/ai-assurance/sandbox/) + [AIVF Wrapped 2026](https://aiverifyfoundation.sg/events/aivf-wrapped-2026-the-year-of-agentic-ai/) | 首屏直接给 **30 Applications / 14 Industries / 12 Geographies**；用 case studies 与年度汇总证明“被用过”；量化且带机构出处 | 把数字放前面；报告用 case/report 卡片展示；明确外部使用是谁 | 不把我们的 1 次 internal self-use 写成 external adoption；不借他们的数字 |
| [UK AISI Inspect](https://github.com/UKGovernmentBEIS/inspect_ai) | 一句话定位 + 开源入口 + **200+ pre-built evals** + quickstart；开发者路径很短 | 一句 identity；一条 clone/pytest/copy 路径；“先去仓库看”不藏在页脚 | 不以为“工具开源”就等于被采用；不把仓库 star 当质量 |
| [MLCommons AILuminate](https://mlcommons.org/2026/10/ailuminate-safety-1-2-1-and-jailbreak-1-1/) | 版本号、发布日期、27 systems 的公开结果、按需服务；有 version history | 所有数字带日期/版本；把竞品报告当公开文档 | 不装成“benchmark-as-a-service” |
| NN/g [Trustworthiness in Web Design](https://www.nngroup.com/articles/trustworthy-design/)、[Progressive Disclosure](https://www.nngroup.com/articles/progressive-disclosure/) | 可信度来自 upfront disclosure、current content；默认只给最重要的选项，深层细节留给点开 | 首屏先说边界；“四值交互”先给四场景，详细 gate 展开；FAQ `<details>` 收深内容 | 不堆 40 个链接到首屏；不把“信息多”写成“一次性全倒出来” |

## 3. 页面信息架构（`site/index.html`）

1. **Topbar**：Logo、预览徽标、5 个锚点、GitHub 外链。
2. **Hero**：一句中文 + LGD 三律英文小字 + 四值示例 receipt 卡 + 当前 main / 日期 / prototype 提示。
3. **数字条**：12 files / 99 tests / 1 internal self-use / **0 independent**（最后一项故意不淡化）。
4. **最大增值 6 卡**：四值、E0–E4、scope+时效、负控 first、注册≠授权/签名≠事实、九声只是 route。
5. **流程 5 步**：request → route → instrument → receipt → claim outcome/reliance；附 **issue #21 的真实自用轨迹**。
6. **交互四值演示**：四场景按钮 → 真实 `claim_outcome` 输出（outcome、requirement chips、5 gates、first blocking gate、next action）。
7. **欢迎使用**：路线 A 公开 issue；路线 B clone+pytest+copy；local manifest 命令。
8. **报告库**：9 张卡，按 overview / audit / research / method / selfuse / tests 筛选 + 搜索。
9. **边界**：大字 quote、7 条 not / FAQ details（四值、E 级、demo key、竞品、自测可靠性、引用）。
10. **Footer**：基线 main SHA、日期、无 cookie / 无第三方脚本声明、GitHub/request/CI。

## 4. 交互设计（为什么这些，不是装饰）

- **四值演示** 不是用 JS 现算，而是把 `lab-v0/claim_outcome.py` 对同一 receipt（LAB-20261219-0001）的四个真实输出预先写入 `site/data.js`。用户点场景只切换展示；不会假装前端能评估任意 claim。页面明确写“静态预计算 / 原型语义 / 不是授权”。
- **报告筛选与搜索**：纯客户端 `textContent` 匹配；无网络请求。空结果显示空状态。`aria-live` 报数量。
- **复制命令**：`navigator.clipboard`，失败退回 `window.prompt`；方便真要本地复跑的人。
- **FAQ details**：不用手风琴插件；原生 `<details>` 自带键盘可用。
- **键盘**：scenario 用 `role=tablist`/`role=tab` + Arrow/Home/End；所有控件有 label。`prefers-reduced-motion` 关闭过渡。
- **No web dependencies**：无外部字体、脚本、图片、analytics、cookie。GitHub 链接只在你点击时离开本站。

## 5. “准确”的展示规则（写作时的硬约束）

- 每个数字一行内带**日期/来源**；如 `99 tests @2026-12-20`，不写“经过验证的 99 tests”。
- 一律分 **self / internal / external**。`0` 就写 `0`，不用“起步阶段”掩盖。
- 用 **已发生的事**：`issue #21 → lab-run → run 50569598141 → route → AITB selftest → REL-20261220-0010`；不写“自动、智能、实时”这种没有时效/边界词。
- **禁止词**：`领先 / 首创 / 唯一 / 断崖式 / 世界第一`（没有外部对照证据时不出现）。
- 把“不做什么”写成一等公民：不是认证、不是独立第三方、不是 SLA、不是通用执行器、不是九个 LLM。
- 竞品只引公开来源，必须标 A/B/C 级；能自己跑的数字（GitHub API 3581 stars 等）仍只是“当时数”。

## 6. 可访问性与隐私

- `<html lang="zh-CN">`、`skip-link`、landmark（header/main/footer/nav）、`aria-label`、可见 `:focus-visible`。
- 颜色不是唯一信号：gate 同时写 `PASS / FAIL / NOT_EVALUATED` 文本。
- `prefers-reduced-motion`；响应式 1000/760px 断点；移动端 nav 可横向滚动。
- 无追踪器、无 cookie、无 localStorage 读写；报告筛选只在内存。
- 外部链接均 `target="_blank" rel="noopener noreferrer"`。

## 7. 主要来源（2026-12-20 访问）

- TRACE Registry：http://agentrust-io.com/registry/ （直接抓取；含 3 entries / 2 checkpoints / 1 witness / 2 mirrors、limits）
- TRACE limitations：http://trace.agentrust-io.com/LIMITATIONS/
- AgenTrust home：http://agentrust-io.com/ ；“Four questions…”与“this proves / does not prove”可见页文本
- AI Verify Sandbox：https://aiverifyfoundation.sg/ai-assurance/sandbox/ （30/14/12）
- AIVF Wrapped 2026：https://aiverifyfoundation.sg/events/aivf-wrapped-2026-the-year-of-agentic-ai/ （30+、14、12、13 new case studies）
- UK AISI Inspect：https://github.com/UKGovernmentBEIS/inspect_ai （GitHub API：3581 stars / 1136 forks；README 摘要 200+ evals）
- MLCommons AILuminate：https://mlcommons.org/2026/10/ailuminate-safety-1-2-1-and-jailbreak-1-1/ （27 systems、2026-10-29）
- NN/g Trustworthiness in Web Design：https://www.nngroup.com/articles/trustworthy-design/
- NN/g Progressive Disclosure：https://www.nngroup.com/articles/progressive-disclosure/
- 我们的竞品 v2 报告：`docs/LGD-LAB-COMPETITIVE-REPORT-20261220.md`


## 8. 最终 logo 与宣传语（owner 采用）

- 使用 owner 提供的最终 lockup：shield + flask + orbit + **LGD Lab** + **Open AI Trust Laboratory** + **Test · Verify · Trust**，存 `site/assets/lgd-lab-logo.png`，用于 header / `og:image`。
- favicon 与 footer 保留同母题的 `logo-mark.svg`。
- “Test · Verify · Trust” 作为品牌口号可以：三段短、动作清楚、与“测试—验证—信任”的流程一致。
- 但 `Trust` 必须只是**志向/品牌词**，不能写成 certification、independent review 或结果 verdict；页面 FAQ 已写明：Trust 要靠公开证据赢取，不能被 logo 宣布。我们的 verdict 仍是四个 check outcomes。
- 建议对外每处出现 logo 的页面都邻近 “Public preview / not a certification”，避免被读成认证徽章。


## 9. 语言（2026-12-20 owner 指令）

- 公共页 **默认英文**（`<html lang="en">`）；所有正文、导航、报告卡、FAQ、错误/空状态都是英文。
- 顶栏保留一个中文按钮 **“中文”**（`lang="zh-CN"`），点击到中文 handover：`docs/LAB-V0-HANDOVER-20261219.md`。不是伪造整页翻译；按钮明确是 handover 链接。
- JS 里的 gate label / outcome title / result count / copy feedback 也切为英文，避免英文页里夹中文标签。


## 10. SynomosAI 母品牌核心（owner 提供的 2026-12-20 截图）

- 采用：`SynomosAI` — **Human & AI, Living and Evolving Together.** / 人与 AI，共生共进。
- 品牌哲学：**Symbiosis · Governance · Co-evolution** / 共生 · 共治 · 共进化。
- 页面只在底部 `#synomosai` 区块出现母品牌：不覆盖 LGD Lab 的 `Test · Verify · Trust` 实验室口号、不放在首屏抢走“我能怎么用”的信息。
- 连接句：LGD Lab 是 ecosystem 的 evidence workbench（测仪器、记运行、显式写边界）；页面仍保留 `not a certification` 与 demo key 边界。
- 母品牌文案是“哲学/why”，不能替代独立证据/四值/权限；我们不用“共生”修饰结果 verdict。
- 完整组织文化规划：`docs/LGD-LAB-ORGANIZATIONAL-CULTURE-20261220.md`（v0.1 草案）。
