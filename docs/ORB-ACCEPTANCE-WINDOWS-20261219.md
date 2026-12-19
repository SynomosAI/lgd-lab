# ORB main 的 acceptance 在 Windows 上自己跑了一遍（2026-12-19）

> 这是我自己在本机跑的一次 acceptance，不是引用报告。主克隆 `work/orb-current-20261219`，HEAD `d6a2e9a64886b298f5d01e989c28f170a3cb7a80`，树干净。`acceptance.py --out-dir` 写到独立目录，没有改被检树。

## 结论

在 **通过 ORB 自己的 outsiders preflight** 之后，Windows / CPython 3.13.15 / win32 上：

**69 PASS、4 FAIL、1 NOT_APPLICABLE（共 74 stations），exit 1。**

`binding.tested_commit_sha = d6a2e9a64886b298f5d01e989c28f170a3cb7a80`，`tree_dirty = false`。

所以至少在这个环境里，**当前 main 不是 73/73**。三个来源不是同一个东西：

- 仓库里 `acceptance_report.json`：2026-12-13，测的是 **3aeca12…**，73/73（旧提交）。
- `STATUS.md`：12-16 “73 of 73” 写明是 **commit 1a452729 plus the repair branch that carries this page**，不是当前 main d6a2e9a。
- 本次：当前 main d6a2e9a + Windows，**69/74**。

## 第一次跑是无效的，我先修了 preflight

第一次直接跑：**62/74 PASS、11 FAIL、1 NOT_APPLICABLE**。随后跑 `python tools/preflight_outsider.py --repo .`，它明确报：

- `git at ...\git.CMD is not runnable by subprocess`（Windows 的 .CMD shim，Python 起不了）
- `node not on PATH`
- console encoding cp936

按它说的修：PATH 最前放真实 `git.exe`（`...\mingit-2.56.0.4\cmd`）和 Node 目录，`PYTHONUTF8=1` / `PYTHONIOENCODING=utf-8`。preflight 变成 **all checks passed**，然后重跑得到上面的 69/74。**62/74 不算数**，不应当拿它来判断 ORB。

## 4 个 FAIL 是什么

1. **the bench finds its own contradictions** — 10 checks, 2 gaps; 4 problem。明细点名：
   `BROKEN pages agree with scripts: report says PASS, now FAIL`；
   `BROKEN the gap registry no longer matches the checks`；
   `BROKEN self_diagnosis_report.md is stale`。
2. **two machines agree, or someone says why** — 明细：`independent runner rc=1`；后面仍有 `2 runs, 36 stations, 36 agree, 0 differ`。
3. **a claim of being better must run** — 受第 2 条影响：`on 'two machines agree, or someone says why', which is not passing in the last run (False)`。
4. **the order the derived files are rendered in is written down, not remembered** — `not run: diagnose, complexity, trust, ip, dataset, engines, merge, quality, number_check, loop, explain, reread, recompute, dispute, manifest -- the plan stops at the first disagreement`。

1 个 NOT_APPLICABLE 是 **pinned theory texts**：`_remote/ is not in this checkout (it is gitignored)`，要 `python pins_fetch.py --fetch` 才能跑到；没有把它算成 PASS。

## 怎么读

- 这证明的是：**在我们的 Windows 环境、当前 main d6a2e9a、preflight 通过后，acceptance 不是全绿**。不能再说“ORB main 73/73”，也不能把我们没跑过的 Linux/他们 CI 的结果当作已经复现。
- 第 2 条里有 `independent runner rc=1`，可能是 Windows 子进程/路径问题；第 1、4 条看起来更像树内的页面/派生文件不同步。**我没有把它们逐条判成仓库 bug**，需要维护者在 Linux 复跑或看日志才能定性。
- 这和 12-18 Muse 的“修红分支 66/74”不同：那条是尚未合并的修复分支；我们这次测的是 main 本身。
- 没有往 ORB 的 issue 发任何东西；先放报告和实验室的 health 里。

## 可复核

- 结果：`work/orb-acceptance-out-20261219-preflightfix/acceptance_report.json`、`.md`
- 修 PATH 后 preflight：all checks passed
- 运行前 `git status --short` 空；`binding.tree_dirty:false`
- 环境：CPython 3.13.15 win32 AMD64，UTF-8；`environment_fingerprint=env-e0aa9d5f`，`rule_version=rules-360849be`，`plan_hash=sha256:1c927f288cd7c8cf`。


## 追加：Linux 容器复验也是 69/74，同样的 4 个 FAIL

为了排除“只是 Windows 的问题”，把同一棵 d6a2e9a 的 clone 挂进 `python:3.13-slim` Linux 容器（CPython 3.13.18 linux x86_64，装了 git、nodejs、`pip install -r requirements.txt`，preflight 通过），同样 `acceptance.py --out-dir`：

- **69 PASS / 4 FAIL / 1 NOT_APPLICABLE / 74，exit 1**；`tree_dirty=false`，tested commit 同 d6a2e9a。
- 四个 FAIL 的名字与 Windows 一样：own contradictions；two machines agree（independent runner rc=1）；a claim of being better must run；the order the derived files are rendered in。
- 第一次 Linux 容器少装了 requirements 里的 asn1crypto，得到 67/74，其中多一条 environment FAIL 和 audit 项；补装 requirements 后回到 69/74。那 67/74 是环境不全，不当 ORB 的结果。

这提高了把握：**当前 main d6a2e9a 不是 73/73；Windows 和 Linux 各跑一次，都是 69 PASS、4 FAIL、1 N/A。** 仍只是一台机器上的两个环境、不是 ORB 官方 CI 的替代；四个 FAIL 的具体原因还没有逐条定责。


## 已向上游报告（2026-12-19）

ORB issue **#108**: https://github.com/SynomosAI/open-review-bench/issues/108
标题: `acceptance on main d6a2e9a: 69/74 on Windows and Linux (4 FAIL, 1 N/A)`
正文问的是“我是不是跑错了，还是 main 现在就知道是红”，带两个环境的命令、结果、四条失败名和 gist 上的完整 JSON：
https://gist.github.com/zhaoxinghua09-cell/00315d495b657ea896ddcc830997a2f9
身份 zhaoxinghua09-cell；发前查过近期 issue 没有同主题；发后 API 回读 state=open，comments=0。


## 追加 2：照 issue 里自己的问题去 fetch 之后：70/74，0 N/A，同样 4 FAIL

在 Windows 同一个 clone 上跑 `python pins_fetch.py --fetch`：5 个公开 theory text 下载并校验（5 downloaded, 0 refused）。再跑 acceptance：**70 PASS / 4 FAIL / 0 NOT_APPLICABLE / 74，exit 1，tree_dirty=false**。`pinned theory texts` 变 PASS；四个 FAIL 名字不变：own contradictions、two machines agree、better claim must run、derived order。

已作为 issue #108 的 follow-up 评论：https://github.com/SynomosAI/open-review-bench/issues/108#issuecomment-7856896332
新 JSON: https://gist.github.com/zhaoxinghua09-cell/675e629e52800762af13365ee0d331f7

截至发这条评论，issue #108 的评论是 2 条：一条 GitHub Actions bot 的 SUBJECT（它把它当 claim 了，不是人的回复），一条是我的 follow-up。没有维护者回复。


## 追加 3：main 前进到 a64b1f4 之后仍是 70/74

开 #108 后，ORB 的 record bot 推了 `a64b1f4ef6ad038b464710dfbb3787203c16b88a record: issue #108`（只改 `REPORTS.md` 加 1 行；`d6a2e9a..a64b1f4` 1 file changed, 1 insertion）。拉取到这个新 main 后重跑：

**70 PASS / 4 FAIL / 0 NOT_APPLICABLE / 74，exit 1，tree_dirty=false，tested_commit=a64b1f4…**。四个 FAIL 名字与 d6a2e9a 上相同。所以 1 行 record 没有改变结果。
