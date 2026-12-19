# 公共测试台/Assurance Lab 的外部标杆（2026-12-19）

> 读了公开页面，没有去跑对方的产品，也没有核他们的内部数字。下面写的“别人做了什么”都是其公开自述；我们自己的位置按 `work/lab-v0-20261219` 和 ORB/AITB main 的本地克隆来算。来源在文末。

## 一句话

我们想做的“任何人/他们的 AI 投一个测试，台子自动测、给改法、上公开报告墙”在市场上不由一家独占。
最好的一批机构各有强项：**AI Verify／IMDA** 强在真实配对的 test cases 和生态；**UK AISI 的 Inspect** 强在开源评估框架、被别的机构采用；**MLCommons AILuminate** 强在固定量纲、可比的公开成绩页。我们在它们之间能站住的位置，不是再做一个大模型排行榜，而是把“**测仪器本身 + 留可复算的 claim receipt**”做成标准/审核能直接引用的那一层。

## 一、四个最值得看的外部对象

### 1. AI Verify Foundation / IMDA（新加坡）

- AI Verify 是一套 AI governance testing framework + software toolkit；Project Moonshot 是把 LLM benchmark 和 red teaming 放在一起的开源测试工具集，并接 IMDA 的 Starter Kit（2026-01 版）。[AI Verify Foundation](https://aiverifyfoundation.sg/) · [Project Moonshot](https://aiverifyfoundation.sg/project-moonshot/)
- Global AI Assurance Sandbox 不是自己跑所有测试，而是**把 AI deployer 和 specialist technical testers 配成一对**，做真实应用的测试；2025 年的 pilot 资料说已配对 17 个 deployer 和 16 个 tester；2026 的回顾写到最新 cohort 有 13 对，并有 case studies / findings / lessons。[Sandbox](https://aiverifyfoundation.sg/ai-assurance/sandbox/) · [pilot 报告](https://assurance.aiverifyfoundation.sg/wp-content/uploads/2025/06/Assurance-Pilot-Main-Report.pdf) · [2026 回顾](https://aiverifyfoundation.sg/events/recap-of-ai-assurance-exchange-ise-and-atxsummit-2026/) · [OECD 条目](https://oecd.ai/en/dashboards/policy-initiatives/global-ai-assurance-sandbox)
- 值得借的：**“配对 + case study”本身就是产品**。不是发个工具就完了；让真实 deployer 带着自己的问题来，结束后公开一条有来龙去脉的案例。它还说明“专门测试机构”是一个真实存在的角色。

### 2. UK AI Security Institute - Inspect / Inspect Evals

- Inspect 是英国 AISI 和 Meridian Labs 开发的开源 LLM 评估框架，支持 coding、agentic、reasoning、knowledge、behaviour、multimodal；Inspect Evals 有 200+ 个 pre-built eval，可跑在任何模型上。[Inspect](https://inspect.aisi.org.uk/) · [Inspect Evals](https://inspect.aisi.org.uk/evals/) · [AISI 工程手册](https://www.aisi.gov.uk/blog/releasing-aisis-engineering-playbook)
- Brookings 的综述写到它被 METR、Apollo Research、CAISI、其他国家 AISI 和前沿实验室采用。[Brookings](https://www.brookings.edu/articles/how-are-countries-evaluating-ai-models/)
- 值得借的：**装得下、跑得动、别人愿意接的评估接口**。它的生态位是“评估的公共语言/执行引擎”，不只是自己的排名。
- 和我们不同：Inspect 测模型能力/行为；AITB 测“做判断的那件仪器”。两者可以接，不是同一层。

### 3. MLCommons - AILuminate

- 官方结果页（Safety 1.2.1，English US，2026-10-29 发布）当时列了 **27 systems**，每个给 overall 和 12 个 hazard category 的 percentile，量纲对照一套固定参考系统。页面自己写：**a score is not a certification，且不设定可接受安全阈值**。只和同版本的结果可比；不能拿 v1.0 的 grade 比 v1.2.1 的 percentile。[AILuminate Safety results](https://mlcommons.org/ailuminate/safety/results/) · [AILuminate](https://mlcommons.org/ailuminate/)
- 值得借的：**公开成绩页的读法**：先写清这个数字测了什么范围、和谁可比、不是什么。它把“可以引用的一句话”和“不能越过的边界”放在同一页。
- 和我们不同：AILuminate 是模型/系统的安全基准，按 hazard 给分；我们的 ORB 是对一条 claim 的缺口判定，AITB 是 instrument-level 的负控测试。不能混说成一个评分。

### 4. 认可（accreditation）体系：ISO/IEC 17025 / 17029 / 17065 / 42006

- 2026-11-19 的 ARGA 报告把 AI assurance 的 conformity assessment 术语分开：audit / testing / verification / certification / accreditation / notification，逐一对照 ISO/IEC 42001、42006、17021-1、17065、17025、17029、17011。[ARGA 报告页](https://argaobservatory.org/en/report/international-standards-for-conformity-assessment-certification-and-accreditation)
- 一篇台湾 TAF 的会议材料写明：当前国际认可组织关注的重点是已取得 ISO/IEC 17025 认可的实验室如何用 AI 工具；**针对 AI 产品测试实验室的专门认可还在早期**。[TAF PDF](https://www.taftw.org.tw/system/modules/com.thesys.project.taf/pages/process/doc-download-process.jsp?docPath=/files/document/60-2.pdf)
- 值得借的：要成为“标准审核来调报告”的那一层，未来需要的不是再一个 GitHub 仓，而是可信度手续：范围、人员能力、独立性、复核、记录保存、申诉。哪些该自己先做、哪些要等，得分开。
- 我们不该说的：现在没有 17025/17029 的认可，就不要叫 accreditation，也不要说 certified。ORB 写“not a body”、AITB 写“not a certification”是对的。

## 二、我们和这些最佳实践比：差在哪，强在哪

| 维度 | 最好的一批 | 我们（ORB + AITB + lab-v0） |
|---|---|---|
| 真实使用 | AI Verify 有 17 对 pilot 配对、13 对 cohort 的公开 case；AILuminate 有 27 systems 的官方结果 | ORB REPORTS 台账 6 次本台外部跑、16 次 sister repo（12-19 快照）；AITB 公开 4 个 preset；**没有运行中的服务** |
| 入口 | AI Verify 有官方对接流程；Inspect 一条 pip install 就上手 | ORB：GitHub issue / Action；AITB：本地 CLI；lab-v0：本地 request / runner，非服务 |
| 可比的统计 | AILuminate 有固定量纲、12 类、只比同版本 | 有 receipt、wall、health、dossier；统计仍是样例；没有公开的长周期趋势/注册队列 |
| 独立性 | case 里有 testers 与 deployers 分开；AISI 是政府机构 | 外部台账与自己样例分开；我们自己仍是 same-operator；没有第三方 witness |
| 开放工具 | Inspect 有 200+ evals，跨机构采用 | AITB 的负控-first、四态、manifest；ORB 的确定性 matcher 与 receipt |
| 权威/责任 | 有政策地位、认可体系、标准化组织的关系 | **没有认证/认可**，对外只能作为“证据输入” |

我们的差异点（theory 能打的地方）：
1. **“先让仪器失败”的负控纪律**，测的是 judge/checker 自己，不是又一个模型分。
2. **缺证据不算过 + 四值/四态分开 + claim→receipt→lifecycle**，一条断言可以追溯、复算、修订。
3. **同一个 lab 里同时有 claim 层（ORB）与 instrument 层（AITB）**，能回答“你的检查器自己可信吗”，再回答“这条主张有没有证据”。大模型榜没有这一层；Inspect 是评估框架，不测自己的量具。
4. **no-model / no-certification 的克制**：容易让标准/审核的人引用。这不是弱点，但要有真实 external receipts 才算数。

不能说“全面超越”。有公开证据强过我们的：真实使用量和案例、开源引擎的采用面、固定量纲的公开可比性、制度上的认可。我们目前只是**方法论与 receipt 的雏形**，还没有它们的 distribution。

## 三、接下来四件事（按能复算的价值排）

1. **把一份真实外部 case 写完整**：不是再收一条“我跑了”的数学，而是 deployer 问题 → 测试方法 → 发现 → 改了什么 → 重跑 → 是否仍红。AI Verify 的 case study 已证明这是强需求；我们当前 `lab-v0` 里只有样例，没有这种 case。
2. **我们的“量纲”要固定**：像 AILuminate 那样明写本版本覆盖哪几类、只和同版本比；给 receipt 加 `scope` + `expires_at`，避免“去年 73/73”被当今天。
3. **把 instrument 层送进别人能跑的入口**：Inspect 的 200+ evals 告诉我们，生态靠“别人能直接跑”而不是多写 docs。AITB 至少做可复用的 GitHub Action preset 包；ORB 的 issue 入口是最小的现成前门。
4. **认可放在后头**：先找 1–2 个 standards/review 场景（W3C/IETF/ITU 的 conformance/review），用 dossier 让审核可以引用一条报告；有真实引用后再谈 ISO/IEC 17025 scope 与 formal accreditation。

## 四、来源清单（2026-12-19 访问）

- https://aiverifyfoundation.sg/ · https://aiverifyfoundation.sg/project-moonshot/ · https://aiverifyfoundation.sg/ai-assurance/sandbox/ · https://aiverifyfoundation.sg/events/recap-of-ai-assurance-exchange-ise-and-atxsummit-2026/
- https://assurance.aiverifyfoundation.sg/wp-content/uploads/2025/06/Assurance-Pilot-Main-Report.pdf · https://oecd.ai/en/dashboards/policy-initiatives/global-ai-assurance-sandbox
- https://inspect.aisi.org.uk/ · https://inspect.aisi.org.uk/evals/ · https://www.aisi.gov.uk/blog/releasing-aisis-engineering-playbook · https://www.brookings.edu/articles/how-are-countries-evaluating-ai-models/
- https://mlcommons.org/ailuminate/safety/results/ · https://mlcommons.org/ailuminate/
- https://argaobservatory.org/en/report/international-standards-for-conformity-assessment-certification-and-accreditation · TAF 会议 PDF 同上
- 我们的：`work/lab-v0-20261219/`、`reports/ORB-AITB-LAB-ASSESSMENT-20261219.md`
