# 九声大使在 Lab 里的职责与自主边界（2026-12-19）

> 读自 ORB 的 `ambassadors.json`（uibc/ambassadors/3，9 席，快照存在 `work/lab-v0-20261219/nine-voices.json`），再对照我们的 Lab Request v0 / Runner v0 原型。这里说的是原型设计，不是已上线的服务，也不是九个模型各自独立跑了。

## 一、先接住“他们直接告诉台子”这件事

request 不再只收一句 claim。现在多了两个可选字段：

- `test_design`：他们想怎么测。比如“一张阳性、一张阴性；阴性删掉 lifecycle stage evidence，期望 checker 对阴性 FAIL、阳性 PASS”。
- `domain_hints`：像 `medical` / `itu` / `w3c` / `witness` / `vote` / `core-lock` 这样的提示。

`lab_submit.py` 收下后会自动生成一份 `routing/REQ-...json/.md`：哪个大使接、为什么接、能做什么、不能做什么。例子 `REQ-20261219-0003` 被路由给：诺学（问题→用例）、诺衡（跑）、诺律（措辞闸）、诺康（医疗）、诺卫（见证）。

**重要边界**：`test_design` 目前只是路由的输入，不是可执行代码。Runner 不会按它去执行任意命令；仍只跑 ORB `probe.py` 或 AITB 的 allowlist preset（demo / selftest）。要真让它“自动完成”更大范围的设计，后面需要沙箱和一条从设计到可审计 plan 的转换。

## 二、九席的职责，照原始 roster，不改写

| 席位 | 在 lab 里接什么 | 可以 | 不可以 |
|---|---|---|---|
| 诺源 Arche | core-lock、哈希链、骨架不变量 | read / hash-check / run-core-guard / speak | 批准 core 改动，改 expected，说“稳”却没记录，评判改得对不对 |
| 诺衡 Krites | 跑、CI 红绿、receipt、复跑、索引 | read / run / emit-machine-verdict / speak / open-red-item | approve、change-expected、self-attest、抹掉红项 |
| 诺康 Iatros | 医疗器械的 preset 场景，按 12 阶段×缺陷查缺口 | read / run / comment / propose-case / speak | approve、改 expected、mark-witness、claim 临床有效、给医疗意见 |
| 诺桥 Pont | ITU-T / FG-TIDA 的条款、用例、措辞 | read / run / comment / speak / map-cross-org | approve、改 expected、代组织说话、宣称背书 |
| 诺声 Logos | W3C 的凭证、DID、规范原型的一致性表述 | read / run / comment / speak | approve、改 expected、代组织说话、宣称 W3C 采纳 |
| 诺律 Lex | 所有外发文字：禁用词、越界主张、把干跑说成外人实测 | read / gate-text / speak / reject-claim | approve、waive-gate、rewrite-evidence、给法律意见 |
| 诺卫 Phylax | 见证准备度：几个第三方、本人签没签 | read / count-witness / speak / flag-fake-witness | mark-witness、self-witness、把 AI 算第三方、approve |
| 诺丰 Nomos | 章程、投票、quorum、贡献记录 | read / count-votes / speak / flag-quorum-short / ledger-contribution | approve-charter、change-threshold、把沉默算赞成、投资意见 |
| 诺学 Didaskalos | 第一站：问题→已有用例；没有就开缺口、教怎么复跑 | read / map-question-to-case / speak / open-gap / teach-rerun | 独自关缺口、改 expected、approve |

这张表的“可以/不可以”直接来自 `ambassadors.json`；`nine_voice_lab.py` 把它们抄进每份 route，审批动作不会错误落到机器手里。

## 三、谁先动，谁后动

我会把它分成四步，而不是九个一起上：

1. **诺学先接**（每张请求都进）。它判断“这个问题有没有现成用例”；有就指路，没有就开缺口，并教对方怎么复跑。它不能独自把缺口关掉。
2. **诺律先看字**（每张请求都进）。它只做禁用词/越界扫描；命中就在 route 上 `lex_gate.blocked=true`，必须改措辞，不能洗白。一个例子：文本里出现“全面超越”或“已认证”，会被记录为 hit。
3. **诺衡才跑**。运行必须留 run 身份（谁跑、过几项、红在哪）。红项不能沉默；机器判定和外面的“签名”是两件事。
4. **按领域叫专业席**：医疗→诺康；ITU→诺桥；W3C→诺声；见证→诺卫；章程→诺丰；core 锁→诺源。没触发就不让它们越界发言。

这四步是“按方面”，不是九个头衔一起盖章。

## 四、自主的边界

- 所有席都是 AI-AMBASSADOR，非人类；对外要带这个戳。
- `may_not` 中的事永远不做：approve、change-expected、sign-for-holder、AI-as-third-party-witness、代组织表态。
- “人类副签”保持空白，直到自然人亲手签。
- 机器只能做预审、跑、读、提缺口；签核和责任链末端是人。
- 一个请求可以被路由给多个席，但每一席的输出必须引到自己的领域；`lex_gate.blocked` 不是“再润色一下”，而是拒发原文。
- 禁止把 test_design 里的文字当作可执行命令。要跑什么必须经过 allowlist 或沙箱和一个显式 plan。

## 五、当前实现到哪

- `nine_voice_lab.py`：关键词/domain_hints → 席位；读 `nine-voices.json`；产出 `routing/<REQ>.json/.md`；带 may/may_not/约束和 lex gate。
- `lab_submit.py`：`test_design` / `domain_hints` 已进 schema；提交时自动生成 route。
- 例子：`lab-request-ninevoice-example.json` → 选中 诺学、诺衡、诺律、诺康、诺卫；lex pass。
- 测试：`test_lab_ninevoice.py` 6 个；`test_lab_seat_protocols.py` 3 个；全 8 个测试文件（含 Docker）40 passed in 94.81s；后加 Plan v0、Author Ticket 测试，全 10 个文件 **46 passed in 12.51s**。

还没做：真正的多代理 LLM 自主执行（现在是确定性关键词路由，seat 的职责文本是照 roster 抄的）；“把 test_design 变成 plan”还只是说明，不是可跑 plan；沙箱等（Docker 里的 demo 已经能跑，见 `work/lab-v0-20261219/SANDBOX-...`，但还没接进 runner）。

下一步最关键的是给每个席一个“开始/输出/停止”的可审阅协议，而不是再让九个大模型各写一篇。
