## 2026-11-26

- 自上次自省以来无 SPEC 活动，跳过自省。

## 2026-11-27

- 自上次自省以来无 SPEC 活动，跳过自省。

## 人工步骤（SPEC website-home-primary-pages · GitHub Pages 上线）

- [x] `gh auth login`：GitHub CLI 认证（2026-11-27 admin 处置时点核验：已认证账号 fenixsoft，含 repo+workflow scopes）。
- [x] GitHub Pages 启用与首次部署（2026-11-27 admin 处置核验）：Pages 已启用且 build_type=workflow，push main 触发 deploy-pages workflow success，五页实测全 200，站点已上线。
- [ ] `scripts/setup_pages.sh` 缺陷待修（产品脚本，走评审链，不由 admin 热修）：步骤 3/4 校正分支的 build_type 字面量 `github-actions` 非法——GitHub API 仅接受 `legacy`/`workflow`（HTTP 422 实证），对已启用（build_type=workflow）的仓库重跑会在校正分支 exit 1；应改为以 `workflow` 为正确值做幂等判定。
- 完成判定：~~推送 main 触发 deploy-pages workflow 跑绿，https://fenixsoft.github.io/fenixd-website/ 五页全 200~~ ✅ 已达成（2026-11-27 实测）。

## 2026-11-28

### 浪费
- **bigmodel API 停滞 50 分钟贯穿 10 run**
  - 自进化：问题成立 / 建议部分合理 / — 不需要
  - 影响：近 24 小时窗内 14 个 run 有 10 个在 bigmodel.cn@glm-5.3-flash 腿上发生 API 停滞（单次请求往返长时间无响应的空转等待），合计停滞 3007.2 秒≈50.1 分钟纯墙钟等待；最严重单 run 是验证裁决第 1 轮（1045.9 秒 API 时长中停滞 739.0 秒，占 70.7%）。无 run 失败，但全链交付墙钟被显著拉长。
  - 证据：逐 run 回源各 transcript 的 run_metrics（框架逐 run 延迟汇总记录）：planner-judge-website-home-primary-pages-1795752817-a1 stalls=3 total=739.0s max=514.3s；planner-judge-...-1795754185-a1 stalls=1 total=534.2s；planner-plan-...-1795751556-a1（计划起草，即当日初筛离群 run：136 turns/72 文本轮/19.6 分钟/$5.04）stalls=5 total=567.5s，停滞占其墙钟 48.2%；code-review-1795798963 的 bigmodel 腿 1 次 187.3 秒停滞后遇 429，同 run 换道 deepseek 腿 41 turns 零停滞——同窗同机对照。
  - 调查评估：暴露于 website-home-primary-pages SPEC 全链（plan/impl/judge/admin 车道均中招）。已核实：停滞数字全部回源当晚 transcript 内 run_metrics 原始记录，非转引摘要；汇总口径为 10 个停滞 run 的 stall 合计（整窗量，非单车道分量）。根因未定、两假说并存：主假说 bigmodel 服务端限流/降级（硬 429 触发换道 + deepseek 对照腿零停滞佐证），本地网络假说无证据支持但不排除——故只下形态层结论：本窗 bigmodel 腿普遍慢、deepseek 腿干净。与存量工作关系：429 硬错误已有 escalation chain（车道候选换道环）承接，停滞形态无对应机制（见 improvements 配套条目）。结论：约 50 分钟为可止损的纯等待，run 全部成功收尾故无产出损失，属过程性浪费。
  - 建议：短期先把停滞观测升级为信号：日汇总将「单 run 停滞合计>600s 或单次>300s」记 info 级信号留痕（当前只进离群深扫，无实时信号）；机制性止损由 improvements 条目「停滞阈值换道」承接。

### 失误
- **code-fix 车道误伤无测试项目，回归信号三度重发**
  - 自进化：问题成立 / 建议部分合理 / — 不需要
  - 影响：周期 code-review（自动代码评审）01:02 产出 17 条 findings（含 2 条 major 正确性缺陷：build_site.py:238 与 build_proto.py 的 _md_inline 内联代码未做 HTML 转义，`<name>` 类占位符在产物文档中被吞）后，code-fix 车道（评审发现的自动修复车道）因 verify.yaml 缺 regression 段 fail-closed（缺件即拒派）拒派批次，17 条 findings 至窗末 0/17 修复（.fenix/code-review/fix-progress.json：phase=blocked，reason=regression_section_missing）；信号三度重发（本地 01:08:50、01:37:37、02:07:37，第三发在窗闭后 5 分钟实测仍在发生），已烧 2 个 administrator（管理员处置）run 重复同一结论，合计 $2.80、约 710 秒 API 时长、63 turns。
  - 证据：告警 3a1ac2fbcce4（首轮 verify_regression_missing 信号，01:08:50）→ admin-fenixd-website-1795799564（$0.82/19 turns）resolved；告警 87d44d0d0df5（重发，01:37:37，距上轮 resolved 23 分钟）→ admin-fenixd-website-1795801064（$1.98/44 turns）升级人工二选一；信号 521266aaa6fe（第三发，02:07:37）。源码级根因：.fenix/core/code_fix.py:3958 _signal_inflight（信号在途去重门）跳过 handled/escalated 记录——处置一完成即失去去重保护；code_fix.py:5910 守卫对 regression is None 一律 fail-closed、无「无测试体系」豁免口。
  - 调查评估：暴露于 fenixd-website 项目级 code-fix 车道（对已 done 的 website-home-primary-pages 做售后维护批时触发）。已核实事实：admin_alerts.json 30 条记录时间线、两 run transcript 终态字段、守卫与去重门源码行、fenixd.log 18:02:45Z 周期回归巡逻对同一情形仅 INFO 级跳过。根因：框架层缺口（无测试体系豁免缺失 + 去重门对已升级信号失效），非 administrator 处置失误——两轮处置均按手册得出同一正确结论（项目确无测试体系，regression 段依 .fenix/verify.yaml 2026-11-27 头注有意省略），第二轮已正确识别结构死环并升级人工。与存量工作关系：spec/changes/ 仅 website-home-primary-pages（已 done）、spec/archive/ 为空，无在飞 SPEC 与此相关，非重复立项。结论：结构性死环，升级 7eb7f1e8c368 的人工裁决是当前唯一出口，重发环每约 30 分钟将继续消耗 administrator run。
  - 建议：人工对升级 7eb7f1e8c368 尽快二选一，建议优先「声明无测试体系」方向而非整体停用 code-fix 车道（保住后续 findings 自动修复能力；两选项原文在处置记录 48e8f3a15ef4）；17 条 findings（2 条 major 转义缺陷）在车道解除前需人工修复或另立 SPEC。框架侧豁免通道见 improvements 配套条目。

### 可改进
- **API 停滞无换道机制，单次空转最长 534 秒**
  - 自进化：问题成立 / 建议合理 / ✓ 值得立项 · 处理：待处理 · 删除：是
  - 影响：复发敞口：bigmodel 腿停滞形态复现时，同等规模（14 run）的一日将再损失约 50 分钟墙钟（本窗实测 3007.2 秒），且单次空转可长达 534.2 秒（≈8.9 分钟）无任何换道或止损动作。
  - 证据：对照实验已在本窗自然发生：code-review-1795798963 在 bigmodel 腿 187.3 秒停滞后遇 429（限流硬错误），escalation chain（车道候选换道环）立即切换 deepseek@deepseek-flash（fenixd.log 2026-11-27T17:06:16Z [provider switched] 记录，chain_index=1，attempt 2/2），后腿 41 turns 零停滞完成——429 有换道、长停滞没有，机制不对称；停滞样本见 waste 条目 run_metrics 回源数字。
  - 调查评估：暴露于 website-home-primary-pages 全链。已核实：run_metrics 双腿对照与 provider_marker（换道标记）记录均在 transcript 内。根因归属：机制缺口——停滞（无错误返回的慢流）不在换道触发条件内，与 429 共用同一换道路径却缺触发；停滞本身的根因未定（服务端降级 vs 本地网络，见 waste 条目），但本提案不依赖根因裁决——无论停滞源于何端，换道均对称有效。与存量关系：escalation chain 换道机制已存在，本条是同路径新增触发条件，非新建机制，非重复立项。结论：证据充分、可立项，新 agent 可据此直接起草 SPEC。
  - 建议：SPEC 提案：runner 层增加停滞换道——单次 API 往返空转超过阈值（建议 300 秒，本窗实测两个 8 分钟级空转样本 514.3s/534.2s）即向 escalation chain 后候选换道（与 429 同路径、共享 attempt 计数），同时把停滞明细（次数/时长/触发换道与否）落盘供回溯；需带防抖（候选环单轮最多换道一次，避免慢而活的候选被频繁跳过）。

- **回执落地核验误报升级，重验 83 秒直达 done 不被认账**
  - 自进化：问题成立 / 建议部分合理 / — 不需要
  - 影响：已发生 1 条 major 误报升级挂起：env_fix_receipt_unverified 4d9d041fd54c（处置回执落地校验失败告警）——实际重验已 22/22 全绿交付 done，处置回执却被错标 receipt_landing=invalid（对账语义失真）；复发敞口：每次「复位重验走快道直达 done」都会复发，单次清理代价 1 个 administrator run（本窗同车道实测 $0.49-$2.21/个）。
  - 证据：时间线已核实：13:05:01 administrator 收 verify_env_blocked（验证环境阻塞信号：pages-live-deployed 场景因 Pages 未上线五页 404 而阻塞）；13:07:02 处置（run admin-website-home-primary-pages-1795755901）写 resolved 并复位重验；13:08:25 重验 22/22 全绿、STATE（框架规格状态账）直达 done（verification-report.md 合成时间戳与 STATE.md updated 一致）；13:17:41 判定窗（10 分钟）满，核验判 invalid 并发升级。源码根因：core/admin_monitor.py:1520 env_fix_receipt_landed 双通道——① STATE 状态严格等值 expected_status（testing），快道 83 秒内 testing→done 直落，窗满采样只见 done；② 仅认 .fenix/runs/ 下 verify- 前缀 run 文件，而本轮重验为 in-process（框架内部验证，不落外部 run 文件：runs 归档 14 个文件无一 verify-*，却完成了一轮 22 场景全量验证），通道②同样落空。
  - 调查评估：暴露于 website-home-primary-pages（已 done）的 env 阻塞处置链。已核实事实：处置记录 74f4260cd981（resolved）、验证报告头 22/22、STATE.md 终态 done、双通道源码语义逐行读核。根因：落地判定过窄——「done」严格强于预期终态 testing+verified，却不算有效落地；in-process 重验产物也不被通道②识别。与存量工作关系：spec/changes/ 无在飞相关 SPEC、archive 为空，非重复立项。结论：结构性误报，且升级告警缺「宿主 spec 已终态自动失效」机制，将永久挂起误导后续人工。归因到单因确定性（源码级），非多假说形态。
  - 建议：SPEC 提案：env_fix_receipt_landed 增加「entry.status==done 视为有效落地（强于预期终态）」分支，并把 in-process 重验的产物指纹（verification-report 轮次指纹）纳入通道②证据；同批给升级告警加宿主终态自动失效（spec done 时未决升级自动闭环留痕）；先人工关闭挂起的 4d9d041fd54c。

- **回归契约三处口径不一，缺无测试体系豁免通道**
  - 自进化：问题成立 / 建议合理 / ✓ 值得立项 · 处理：待处理 · 删除：是
  - 影响：复发敞口：不做豁免通道，code-fix 车道对无测试体系项目持续 fail-closed，每约 30 分钟重发一次信号、每发消耗 1 个 administrator run（本窗实测单 run $0.82-$1.98）；本仓 17 条 code-review findings 修复链持续受阻。
  - 证据：同一情形（verify.yaml 有意省略 regression 段，头注 2026-11-27 已记载「项目无测试体系，不臆造命令」理由）在框架三处组件三种口径：code_fix.py:5910 fail-closed 拒派并发信号；dashboard regression_routes.py:353 autodraft 官方口径「项目无可用测试体系时维持原契约不变并输出 no_test_system marker 结案」；周期回归巡逻 admin_monitor.py:5126 仅 INFO 级「缺段跳过周期回归」（fenixd.log 18:02:45Z 实测该日志）。
  - 调查评估：暴露于 fenixd-website 项目级 code-fix 车道。已核实：三处源码/日志行逐处读核，契约头注在位。根因：框架组件间政策不一致，缺共享的「无测试体系」声明位（如 verify.yaml 契约内 skipped 标记），使各组件各自推断且互不认账。与存量工作关系：administrator 第二轮处置（记录 48e8f3a15ef4）已给出人工二选一（两选项均含停用 code-fix 车道），本条与之互补而非重复——契约内豁免通道保住车道不整体停用，可并行呈报人工。结论：框架侧提案（本车道铁律不改框架代码），落地后 mistakes 条目所述重发环与车道误伤同步消解。
  - 建议：向 Fenix 框架仓库提案：code-fix 车道守卫识别 verify.yaml 契约内「无测试体系」声明标记（省略段+声明=跳过回归门并静默、不再发信号），三处组件（code_fix 守卫/dashboard autodraft/周期巡逻）共用同一判定函数；本仓短期以人工裁决升级 7eb7f1e8c368 兜底。

## 2026-11-29

### 浪费
- **回归契约缺失死循环再烧2个处置run共3.53美元**
  - 自进化：问题成立 / 建议合理 / ✓ 值得立项 · 处理：接受 · 删除：是
  - 影响：延续11-28既有条目（恶化）：窗口内死循环新增第3、4轮处置，2个Administrator（管理员处置）run合计3.53美元、70 turns、574秒API时长，产出仍是同一份「项目无测试体系、regression段合法省略」结论；同型信号累计4轮总代价6.33美元、133 turns、约21.4分钟API时长。复发敞口：守卫源码未改（.fenix/core/code_fix.py:5951 仍对 regression is None 一律 fail-closed、无「无测试体系」豁免口），code-fix 车道（评审发现的自动修复车道）下次被激活即再撞守卫重发信号，单轮代价1.13-2.40美元（本窗实测）。
  - 证据：fenixd.log 四次「已写回归契约缺失信号： verify_regression_missing（回归契约缺失信号）」（UTC 11-27 17:08:50、17:37:37、18:07:37、18:37:37），各唤起一个 admin run：1795799564（0.82美元/19 turns）、1795801064（1.98美元/44 turns）、1795803493（1.13美元/25 turns）、1795804694（2.40美元/45 turns，run_metrics 口径 text_turns=69/113 占比61.1%触发离群线）；第4轮处置自述「第4度复发（约30分钟周期），形成 Administrator 唤起死循环」。
  - 调查评估：在 fenixd-website 项目 code-fix 车道售后维护批派发时暴露。已核实事实：信号时间线、4轮 run 终态成本与 turns、处置记录（admin_alerts.json e46ff01f45c6、72e815baa563 等）四轮结论一致且均按手册正确执行——根因是框架层缺口（派批守卫无豁免口 + 信号在途去重门对已处置信号失效），不是处置失误。与存量工作关系：11-28 todo 失误节已立项此死循环，本窗为其恶化段（+2轮、+3.53美元）；框架运行副本源码已漂移（守卫行号5910迁移至5951）但守卫本体与豁免缺失未变，未闭环。新增未定项：18:37Z 后24小时以上无第5发信号、code-fix 车道 checkpoint（30分钟巡查点）日志完全消失，停发机制多假说并存（checkpoint 激活条件不再满足、blocked 态停止 re-arm、夜间静默窗），证据不足以裁决，故「已停发」不等于「已修复」。结论：升级单 9b0cbf8e7ebd、59a0dfb2818f、998ecf99ec7a 均未人工收口，人工裁决仍是唯一出口。
  - 建议：Administrator/人工对第4轮处置给出的三选一尽快裁决落地：A 停用本项目 code_review_fix 车道、B 以 SPEC 给项目补最小测试体系换 regression 段、C 框架给派批守卫加 no_test_system（无测试体系）豁免口；框架侧优先 C——与 core/dashboard/routes/regression_routes.py autodraft「无测试体系时维持原契约、输出 marker 结案」的既有口径对齐，消除三组件口径分裂。

- **评审积压17条涨到30条只进不出且含1条critical**
  - 自进化：问题成立 / 建议合理 / — 不需要
  - 影响：周期 code-review（只读代码审查）11-29 01:03 花1.69美元、462秒API产出新一轮30条 findings（评审发现项，含1条 critical：原型生成器 build_proto.py:146 md_to_html 返回语句三元表达式优先级错误、无 mermaid 的帮助页正文被整体丢弃；2条 major：内联代码 `<name>` 占位符未做 HTML 转义在产物中被吞），而修复消费方 code-fix 车道仍处于 blocked（phase=blocked，reason=regression_section_missing，total=17、done=0，进度文件自11-28 02:37 未再更新）——积压从17条涨到30条、0条被修复，critical 缺陷已滞留约25小时。复发敞口：审查按周期继续跑则每周期1.69美元持续产出无法消费的 findings。
  - 证据：run code-review-1795885412 终态 cost=1.688247美元；.fenix/code-review/items.jsonl 11-29 01:11 被重写为30条（critical 1、major 2、minor 22、info 5，其中17条指向未入库的 specs/website-home-primary-pages/prototype 目录）；fix-progress.json mtime 11-28 02:37 停在 blocked/17/0；critical 与 build_site.py:238 major 内容经 items.jsonl 原文核实。
  - 调查评估：在 code-fix 车道售后维护批（blocked 态）时暴露。已核实事实：审查 run 本身成功（11 turns，中途2次 API 停滞共384.5秒、单次最长289.2秒，未超车道阈值），浪费在产出侧无消费方。根因归属：上游死循环（同日 waste 第1条）的下游后果，非审查自身失误。与存量工作关系：11-28 todo 失误节已点名 build_site.py:238 major 至今未修，本窗新增的是积压翻倍与 critical 入列；评审积压的处置出口在既有死循环条目的三选一裁决之内，不另立新 SPEC。结论：裁决死循环出口时应把30条积压的分流作为同一动作收口，避免解锁后批次计划与积压清单错配。
  - 建议：随死循环出口一并分流积压：若选框架豁免口（C）则解锁后按 severity 排序消化（critical 先行）；若选停用车道（A）则把1条 critical 与2条 major 转 SPEC 或人工修复、其余降级留档，避免30条 findings 滞留成死库存。

### 失误
- **CDN英文化SPEC目录未入库即灭失审计链断**
  - 自进化：问题成立 / 建议部分合理 / — 不需要
  - 影响：一个与3个已合入提交（908b0b8 英文化+CDN预热、b05cf27 Pages 自定义域、cb2a60d README 对齐，均11-27）同主题的 SPEC，其交付物目录（proposal.md、request.md、.spec.yaml 共2563字节）从未 git 提交，11-28 14:53 被散件盘点提示后已从工作树物理消失，git 全历史零留痕——该需求的提案-评审-验收链路不可回溯，仅剩一条 info 级散件信号证明其存在过。
  - 证据：散件首现信号 e5e52a4692d8（11-28 14:53，目录集合 spec/changes/website-default-en-cdn，3 entries，自带「spec/ 交付物目录不应 ignore，应提交入库」注记）；`git log --all -- spec/changes/website-default-en-cdn` 为空（从未提交）；当前文件系统该目录不存在；对照正面样本 website-home-primary-pages 有 6b7611f、c0d8ed3 两次成文留痕提交。
  - 调查评估：在主树 untracked 散件周期盘点时暴露。已核实事实：目录曾存在（信号 evidence 文件清单）、从未入库（git log --all 为空）、现已消失（ls 与 git status 均无）。「谁删除的、为何删」未核实——多假说并存（人工清理未接管草稿、目录被误删），证据不足以裁决单因，故条目只写到「未入库即灭失」形态层。根因归属形态：SPEC 目录生成后未走入库提交即失去保护，属流程缺口而非一次性失误——散件盘点只发 info 提示、无入库强制点。与存量工作关系：website-home-primary-pages 的同类目录已入库（fcfaf45、8dae1a3），spec/changes/ 现仅剩该目录，无在飞 SPEC 与本条重叠。结论：审计链断裂已不可逆，补救只能是按现存提交重建最小存档或显式记废弃。
  - 建议：若 en-cdn 需求仍有效，按现存三个提交（908b0b8、b05cf27、cb2a60d）重建最小 spec 存档并提交入库；若已废弃则在 PROJECT_LOG.md 补一行废弃说明。框架侧在 spec-review 成文收尾提交中固定「spec 目录随成文一并 git 提交」检查项，杜绝同类灭失。

### 可改进
- **已失效升级告警无自动替代收口机制滞留超24小时**
  - 自进化：问题成立 / 建议合理 / ✓ 值得立项 · 处理：接受 · 删除：是
  - 影响：两条升级告警（escalation，升级人工的告警）在台账分别滞留36.8小时与24.3小时：4d9d041fd54c（env_fix_receipt_unverified，处置回执落地校验失败）的诉求对象 SPEC website-home-primary-pages 已于11-27 12:08 端到端验收通过并合入（23f6b9e、cfbb998），其「预期 testing 态迁移」永久不可能满足，属确定性失效告警却无收口路径；59a0dfb2818f（孤儿处置收敛核查升级，处置组已终态但底层信号未收口）同样悬空。两条每日进日摘要「超24h未处理」，持续消耗人工注意力。
  - 证据：admin_alerts.json：4d9d041fd54c created 2026-11-27T05:17:41Z handled=false；59a0dfb2818f created 2026-11-27T18:23:13Z handled=false；git 23f6b9e（11-27 12:08 验收通过并勾选全部任务）、cfbb998（12:09 merge）、fcfaf45（verification-report 入库）证明诉求对象已终结；11-28 todo 可改进节已独立认定该告警为误报（重验22/22全绿直达 done、回执却被错标 receipt_landing=invalid）。
  - 调查评估：在验证契约 website-home-primary-pages 的售后台账上暴露。已核实事实：告警创建时点晚于 SPEC done 时点约1小时，滞留时长超台账24小时红线；11-28 条目已立项其误报机理与清理代价（复发敞口：每次快道直达 done 的复位重验都会复发，单次清理1个 administrator run）。本窗新增事实仅是滞留恶化进入每日重复提醒态，故标注延续恶化、不重复立项。框架缺口形态：AdminMonitor 已有孤儿处置收敛核查（59a0dfb2818f 即其产物），但对「告警诉求对象已 done 或 archived」无对账替代（supersede，诉求失效即自动收口）路径——失效告警只能靠人工逐条手动 handled。结论：加一条终态对账规则即可消除该类台账积压。
  - 建议：框架侧为 escalation 增加终态对账：告警 expected_status 指向的 SPEC 终态变为 done 或 archived 时自动 supersede 收口并留痕；存量两条人工核实后手动 handled——4d9d041fd54c 按11-28条目结论（已全绿交付）直接收口，59a0dfb2818f 随死循环三选一裁决一并收口。

- **散件gitignore草案生成后无执行通道滞留一天以上**
  - 自进化：问题部分成立 / 建议部分合理 / — 不需要
  - 影响：主树 untracked 散件盘点窗口内发3类提示信号，其中 .local/（gh CLI 运行时产物目录，36字节）与 articles/（4个文件约521KB）的 gitignore 草案已自动写进信号 evidence，但生成后超24小时无任何执行通道，仍滞留；当前 git status 长期挂4项 untracked（.STATE.md.lock、.local/、articles/、spec/changes/website-home-primary-pages/.tasks.md.lock），干扰人工与工具对主树状态的判读；另有34个 entry 约7.6MB 的 specs/ 原型目录归属未裁决。
  - 证据：信号 bbb74613a602（11-28 09:13，.local 1 entry，gitignore 草案行「.local/」）、e5e52a4692d8（14:53，specs 34 entries 7988859字节）、c5c50284327a（15:31，stale 滞留告警：8 entry 超过30分钟宽限，含两个 .lock 文件）；会话起始 git status 快照仍见4项 untracked；specs/ 内含评审 items.jsonl 中17条 findings 的指向对象（原型生成器 build_proto.py 等）。
  - 调查评估：在主树 untracked 散件周期盘点时暴露。已核实事实：三个信号均 info 级（只提示不处置、不唤起人工，属框架有意降噪设计），滞留主因不是框架不告警而是「草案到执行」无闭环——既无人工执行动作项，也不进 SPEC 流；两个 .lock 文件（.STATE.md.lock、.tasks.md.lock）残留另含框架小缺陷：进程终态后自有锁文件未清理，每轮盘点重复入清单。与存量工作关系：specs/ 目录的归属裁决与评审积压条目（同日 waste 第2条）部分耦合——17条 findings 指向该目录内文件，入库与否影响修复批次的合回路径；website-home-primary-pages 的 spec 侧文件已入库，与失误节 en-cdn 灭失条目互为正反样本。结论：补一次 .gitignore 与一次归属裁决即可清零，框架侧加锁文件终态清理可绝后患。
  - 建议：按信号 evidence 中已生成的 gitignore 草案一次性补 .gitignore（.local/ 等运行时产物），specs/ 与 articles/ 由人工裁决后入库或 ignore（specs/ 建议入库以承接17条评审 findings 的修复合回）；框架侧在 checkpoint 收尾清理自有 .lock 文件。

## 2026-11-30

### 浪费
- （当日无）

### 失误
- （当日无）

### 可改进
- **升级人工告警滞留60.8小时，缺时效催办与裁决选项覆盖**
  - 自进化：问题成立 / 建议合理 / ✓ 值得立项 · 处理：接受 · 删除：是
  - 影响：4 条升级/信号类 admin 告警超 24 小时无人处理，最长一条（env_fix_receipt_unverified，处置回执落地校验失败的升级告警）已滞留 60.8 小时，问题第 3 天原样滚存；复发敞口：框架对「升级人工」后的条目无任何再催办/时效升级/一键裁决机制，今后每条升级告警都将重复此滞留——而同窗对照组证明同框架 7.8 分钟即可收口同类升级。
  - 证据：告警 4d9d041fd54c（env_fix_receipt_unverified 升级，spec=website-home-primary-pages）11-27 13:17 本地时间登记至今 handled=false，而其宿主 spec 在 STATE.md 已终态 done（11-27 重验 22/22 全绿，11-28 回顾已源码级核实该告警为落地判定过窄的误报，本日复核 STATE 终态一致），纯待人工关闭；信号 87d44d0d0df5 与 521266aaa6fe（均为 verify_regression_missing 回归契约缺失重发信号，后者 spec 字段为空）分别滞留 48.3/47.7 小时；告警 59a0dfb2818f（AdminMonitor 孤儿处置生效核查未通过、升级人工的 critical 条目）滞留 47.7 小时。对照组：maintree_untracked_stray_escalated（主树 untracked 散件滞留升级）因带 choices 裁决选项 payload，11-29 15:01:40 发出 WARNING → run admin-fenixd-website-1795935887（terminal=success，338.5 秒/1.11 美元/43 turns，唯一停滞 64.9 秒）→ commit 5df208e（15:09:26）收口，全链约 7.8 分钟。源码核实：裁决注册表 .fenix/core/dashboard/data/adjudication_choices.py:519 ADJUDICATION_CHOICES 共 15 类信号（含 verify_env_blocked、maintree 散件等），全文 grep 无 env_fix_receipt_unverified、verify_regression_missing；「超 24 小时未处理提醒」仅进每日自省数据摘要这一被动文本通道。
  - 调查评估：在每日台账对账与 maintree 散件升级处置（admin-fenixd-website-1795935887）对照中暴露。已核实事实：4 条滞留条目 handled=false 的时间线逐条回源 admin_alerts.json；对照组收口链（WARNING 15:01:40 → commit 15:09:26）与 run_metrics、commit 内容（.gitignore 追加 6 行，articles 1 md+4 png 共 568K 完整移入 .fenix/stray-archive/20261129T070933Z/ 带 _manifest.md，零删除）均经 git show 与日志原始汇总行核实。根因：系统性缺口而非处置失误——裁决选项机制（add-human-adjudication-choices 桶体系）与自动执行引擎（core/admin_auto_exec.py，仅自动执行 reversible-experiment 档）均已存在，但两类涉事信号类型恰未登记进注册表，且升级后无时效性跟进闭环，「超24h提醒」写入 todo.md 后无消费者。与存量工作关系：11-28 回顾已蒸馏 receipt 落地判定放宽+宿主终态自动失效（4d9d041fd54c 的根治）与无测试体系豁免通道（回归死循环的根治），本条不重复立项——补的是「根治落地前滞留告警如何被裁决消费」的通知/裁决层缺口；30 条评审积压（1 条 critical 已滞留约 49 小时、fix 车道自 11-28 02:37 blocked）的出口同卡在无人裁决，属同缺口波及面。结论：收口能力已被对照组实证存在，缺的仅是注册表覆盖与时效催办两块小改动，收益直接。残余风险一句：归档散件（articles 568K 内容资产）现存放于 ignored 目录、脱离版本库与盘点保护，属归档选项的既定代价，有 manifest 可寻回。
  - 建议：SPEC 提案（框架侧）：① 在 adjudication_choices.py 注册表为 env_fix_receipt_unverified 登记「确认已修复→resolve 收口 / 环境仍阻塞→重派验证处置」二选、为 verify_regression_missing 登记第 4 轮处置已给出的三选一（停用车道/补最小测试体系/框架豁免），按 state-advance 档标注；② 升级告警超 24 小时未响应时在下一次任意 admin 唤起自动附上该告警与 choices（或 dashboard 置顶），超 72 小时升 severity；③ 落地第一批动作即消化存量 4 条——4d9d041fd54c 可径直关闭（宿主 spec 已 done 的已核实误报）。

## 2026-12-01

### 浪费
- **周期评审第3日空烧1.38美元，积压涨至44条零消费**
  - 自进化：问题成立 / 建议合理 / — 不需要
  - 影响：（恶化，延续 11-29 评审积压条目）周期 code-review（自动代码评审）在修复车道持续阻塞下第 3 次产出无人消费的发现清单：本窗再花 1.38 美元、213.3 秒墙钟，评审发现（findings）积压从上窗 30 条涨到 44 条、仍为零修复，最重的 critical 缺陷（build_proto.py md_to_html 三元表达式优先级错误致无 mermaid 帮助页正文整体丢弃）自 11-29 01:03 发现至本窗末已滞留约 49 小时。
  - 证据：run code-review-1796058294（11-30 17:04Z＝本地 12-01 01:04 起跑）run_metrics 实测：28 turns、213.3 秒、1.3777 美元，内含 1 次 API 停滞 131.8 秒占墙钟 61.8%（bigmodel.cn 腿，transcript 首行 provider_marker chain_index=0）；评审发现清单 .fenix/code-review/items.jsonl 于本地 12-01 01:08 被该 run 重写为 44 条（critical 1、major 4、minor 28、info 11），major 较上窗新增 2 条（build_site.py 冒烟步骤后置于产物 rename、build_proto.py 转义缺陷变体）；修复车道进度快照 fix-progress.json mtime 停在 11-28 02:37 本地，total=17、done=0、phase=blocked，快照与 44 条实况错配较上窗进一步扩大。
  - 调查评估：在 fenixd-website 项目级 code-fix 车道（评审发现自动修复车道）售后维护时暴露。只读核实：run_metrics、items.jsonl 重写时刻与 mtime、fix-progress.json 字段均当晚回源，非转引。根因未变：上游回归契约死循环未裁决（verify_regression_missing，回归契约缺失信号的三选一仍无人收口）致 fix 车道自 11-28 02:37 blocked，评审侧按周期继续产出即持续失血——上窗条目预言的复发敞口「每周期约 1.69 美元」本窗以 1.38 美元兑现。与存量工作关系：11-29 waste 第 2 条已立项同一问题并给出随死循环出口分流积压的建议，本条为该条目的恶化重述（+14 条、+2 major、再耗 1.38 美元），非重复立项，不另设出口。结论：评审 run 本身成功无过错，浪费在产出侧零消费方；新增一点独立事实——fix-progress 快照（17）与积压实况（44）错配扩大，任何解锁方案都不能沿用旧快照排批。
  - 建议：维持 11-29 既有条目出口不变：随 verify_regression_missing 三选一裁决同一动作分流 44 条积压（按 severity 排序、critical 先行）；补充执行约束——解锁批次 MUST 以 items.jsonl 现值重算（44 条），禁止沿用 fix-progress.json 的 total=17 旧快照，否则批次计划与积压清单错配。

### 失误
- **散件WIP处置双重执行，台账留下自相矛盾失败记录**
  - 自进化：问题成立 / 建议合理 / — 不需要
  - 影响：窗内唯一一条 ERROR 日志与一条 failed 处置记录均为误报：主树散件 WIP 处置实际已成功（提交 37afcbd 已落库），但 choice（裁决选项）执行器在 45 秒后复跑同一动作、以「清单陈旧」为名记 ERROR 与「choice 执行未生效」，台账同一处置同时存在 resolved 与 failed/error 两套结论——本次核查初读该 ERROR 即被误导为「文件凭空消失」，审计链路已被实际污染。
  - 证据：commit 37afcbd（散件 WIP 保真提交，7 文件 +14/-6）创建于 11-30 04:39:17Z；fenixd.log 04:40:02.187413Z ERROR「处置 choice 执行失败 choice_id=commit_stray_wip……信号清单内文件已全部不在当刻工作区改动中（同指纹一次性告警，清单陈旧），不产生空提交」；台账 admin_alerts.json 同一信号落三条处置：1679cf91cc10（pending 占位）、efb19a4d8d21（result=failed，错误文案同上）、930d3be527bf（result=resolved 但 error 字段记「choice 执行未生效（commit_stray_wip）」）；run admin-fenixd-website-1796013432（管理员处置 run，169.2 秒/26 turns/0.83 美元）处置摘要自述「执行裁决选项 commit_stray_wip：git add 7 文件 → git commit → 提交 37afcbd」。
  - 调查评估：在 maintree_stray_wip_stale（主树已跟踪散件改动滞留告警）处置时暴露。只读核实：git show 37afcbd 时间戳（+0800 12:39:17＝04:39:17Z）早于 ERROR 整 45 秒，故「清单陈旧」措辞失实——清单并未陈旧，动作刚被本处置自行落地；空提交守卫（不产生空提交）本身行为正确。根因归属证据不足、多假说并存：假说 A 为 admin agent 违反契约（自行 git 执行后又声明 choice_id，致框架执行器复跑）；假说 B 为契约本就允许自行执行加声明，而执行器缺「已由本次处置落地」的幂等对账。现有证据（处置摘要自述、执行器错误文案、无手册原文在手）不足以在两假说间裁决，故只下形态层结论：声明与执行两个环节各跑了一次同一动作，执行器无法区分「已被自己人执行」与「清单陈旧」。与存量工作关系：spec/changes/ 仅 website-home-primary-pages（已 done）、archive 为空，无在飞 SPEC 覆盖此机制；处置业务结果本身无损（提交在库、可 revert）。结论：单次误报、零直接资源损耗，但污染窗内唯一 ERROR 通道与台账语义，且同型双执行若发生在非幂等 choice（如 untrack_stray_wip，散件出库改写 .gitignore）上将不仅是误报。
  - 建议：choice 执行器在「清单内文件已全部不在当刻工作区改动」分支增加一步对账：若清单文件集已被本处置 run 起点之后的提交覆盖（git log 按运行窗过滤），则记「已由处置自行落地（附 commit hash）」的成功语义而非 ERROR；同时在 administrator 手册显式写明「自行执行与声明 choice 二选一」，消除假说 A 的操作空间；错误文案「清单陈旧」改为区分两种形态（陈旧清单 vs 已被执行）。

### 可改进
- **内容草稿型散件三日再生信号，归档失效白名单闲置**
  - 自进化：问题成立 / 建议合理 / ✓ 值得立项 · 处理：接受 · 删除：是
  - 影响：复发敞口：articles/（文章草稿目录，含 md 正文与 4 张配图）作为人类在主树进行中的内容创作，每次内容改动都重置散件盘点指纹再发一轮信号——本窗单日已发 3 条 info 级信号，且 11-28 起连续 3 日再生；一旦滞留累计 24 小时将升级（escalation，升级人工告警）并唤起 admin run（管理员处置 run），11-29 同型处置实测单 run 1.11 美元/338.5 秒，而归档与 ignore 两条既有出路对内容草稿一个已被证明无效、一个方向性错误（会把正被创作的内容资产脱库）。
  - 证据：本窗 3 条信号：4bb7ee4073db（maintree_untracked_stray_first_sight，主树未跟踪散件首现提示，11-30 06:48Z，articles/ 4 entry）、53de0981916e（stale 滞留提示，07:18Z，5 entry——新增 md）、b24b0c618c1f（stale，10:46Z，6 entry——新增 html，证明创作在进行中）；stray_untracked_registry.json（untracked 散件登记表）现存新旧两个指纹条目，whitelist 字段为空 {}；11-29 admin run admin-fenixd-website-1795935887 已把同路径 1 md+4 png 共 568K 归档入 .fenix/stray-archive/20261129T070933Z/，次日同路径散件再现且增长；首现提示自动起草的 gitignore 草案把 articles/ 标注为「运行时产物目录」并建议预防性 ignore——分类与实情相反。同窗另有 51d3457ac0c6、947532558ee8（site/.tmp-build 构建产物首现提示，03:46/03:50Z，每次构建再生 13-15 entry）属该 ignore 而 ignore 掉的另一类。
  - 调查评估：在主树 untracked 散件周期盘点时暴露。只读核实：3 条信号 evidence 与登记表、归档目录、当前 articles/ 实况（md+html+4 png 在盘）逐项回源。已核实事实：归档路径对持续创作无效（11-29 归档后次日再现且内容增长）；ignore 路径对内容资产方向错误（草案成因注释误标「运行时产物目录」）；登记表 whitelist 机制存在但为空置、无登记入口。根因归属：系统性缺口——tracked 型散件归因已有 maintree-interactive-session（主树活交互会话探测）补充，untracked 型盘点无对应归因，人类内容创作会话在主树必然被判为无主散件并进入信号循环。与存量工作关系：与 11-29 既有条目（散件 gitignore 草案生成后无执行通道）互补而非重复——该条解决「构建产物类该 ignore 而没人执行」的缺口（site/.tmp-build 即此条新证），本条解决「内容草稿类不该 ignore 也没人认领」的分类缺口；11-30 处置摘要的建议（2）已预告「同路径反复出现时约定策略」，本窗即其兑现条件。结论：缺口小、证据足，可支撑框架侧 SPEC 提案。
  - 建议：SPEC 提案（框架侧）：① 给 untracked 散件盘点补内容型出路——在裁决注册表为 maintree_untracked_stray_escalated 增加「认领·登记白名单」选项（写入 stray_untracked_registry.json 既有 whitelist 字段并留痕），或给 untracked 盘点加主树活交互会话归因（对齐 tracked 型既有探测）；② 首现提示的 gitignore 自动草案按目录性质分类，内容目录（含 md/html 源）改建议「核对归属后提交入库」，禁用「运行时产物」误标；③ 存量处置：articles/ 待文章成文后人工提交入库，site/.tmp-build 按既有 11-29 条目补 ignore。

## 2026-12-02

### 浪费
- **评审第4轮空烧1.23美元，积压涨至54条零消费**
  - 自进化：问题成立 / 建议合理 / — 不需要
  - 影响：（恶化，延续 11-29 评审积压条目）周期 code-review（自动代码评审）在修复车道持续阻塞下第 4 轮产出无人消费的发现清单：本窗再耗 1.23 美元、171 秒墙钟，积压 44→54 条、仍零修复，其中最重的同一 critical 缺陷自 11-29 凌晨首次入列已滞留约 4 天（≈97 小时）；复发敞口：裁决不落地则每周期 1.2-1.7 美元持续空烧。
  - 证据：run code-review-1796144461（12-01 17:03Z 起跑的周期审查 run）run_metrics（框架逐 run 成本与延迟汇总记录）实测 10 turns/171.4 秒/1.2338 美元，含 1 次 84.6 秒 API 停滞（单次请求往返长时间无响应的空转等待，占 9 轮 API 往返的 11%、整 run 墙钟约 49%）；items.jsonl（评审发现清单）12-02 01:03 本地被重写为 54 条（critical 2/major 4/minor 34/info 14）；fix-progress.json（修复车道进度快照）mtime 仍停 11-28 02:37、total=17/done=0/phase=blocked；4 条升级告警（escalation，升级人工处置的告警）滞留进入第 5 天（admin_alerts.json 台账均在册 handled=false）。
  - 调查评估：在 fenixd-website 项目 code-fix 车道（评审发现自动修复车道）售后维护时暴露。只读核实新增三项事实：① critical 缺陷获运行时实证——原型产物 prototype/help/04-cli.html 实测仅 14 字节（只剩 </body></html> 收尾标签的空白页），证实 md_to_html 三元表达式优先级错误真实存在；② 生产管线无此缺陷——SPEC 交付物 build_site.py:341 用独立 if 语句而非三元表达式，且重验冒烟 help 16 页全 200，波及面收窄为原型归档产物（17 个帮助页中约 11 个无 mermaid 图表的为空白页）；③ specs/（36 个文件）与 articles/（6 个文件）均已入库 tracked，修复合回路径已通。根因未变：上游回归契约三选一裁决（verify_regression_missing，回归契约缺失信号）自 11-28 起无人收口，fix 车道持续 blocked。与存量关系：11-29 waste 条目已立项同一问题，本条为第 4 次（恶化）重述，不另设出口；存量侧本窗有部分兑现——articles/ 内容资产已随主树散件升级处置入库（提交 5333653），主树全净。结论：评审空烧与积压的出口仍在既有三选一裁决内，裁决分诊时应按『缺陷所在文件是否产品交付物』调权——仅波及原型归档产物的 critical 不应压过 build_site.py 等生产文件上的 major。
  - 建议：维持既有出口：随 verify_regression_missing 三选一裁决同一动作分流 54 条积压，批次计划以 items.jsonl 现值重算（禁用 fix-progress.json 的 total=17 旧快照）；分诊排序按『产品交付物优先于原型归档产物』重排权重。

### 失误
- （当日无）

### 可改进
- **评审去重失效：同一缺陷跨轮换壳重复入库**
  - 自进化：问题成立 / 建议部分合理 / — 不需要
  - 影响：复发敞口：周期评审的去重指纹只做精确匹配，未修复缺陷跨轮换措辞重报即被当新发现入库——54 条积压中至少 6 条是 4 个真实缺陷的重复行，账本随每轮评审继续虚增，分诊清单与严重级别计数随之失真（同一 critical 缺陷被计成 2 条 critical + 1 条 major）。
  - 证据：items.jsonl 按（文件,行号）分组回源：build_proto.py:15（HELP_SRC 硬编码仓库外绝对路径缺陷）有 4 份重复条目，first_seen 跨 11-27/11-28/11-30/12-01 四轮且措辞各异；md_to_html 优先级缺陷共 3 份——其中两份落在完全相同的 (file,line)=(build_proto.py,160) 上、去重指纹不同（5d5c33200015 与 3387b87b77fb）且严重级别漂移（11-30 判 major、12-01 判 critical），另一份在行 146（原型文件 12-01 被 d830d0b 改动致行号漂移）；全表按位点归并后仅约 48 个真实缺陷位点。
  - 调查评估：在周期 code-review 积压对账时暴露，是 11-29 既有积压条目（消费侧零消化）之外新识别的供给侧虚增机制。已核实事实：54 条按（文件,行号）归并后约 48 个位点、重复行 ≥6 条；条目自带 fingerprint（去重指纹）字段但仅精确匹配生效，而评审 agent 每轮独立重读代码、独立措辞、行号随文件改动漂移，重报必然换壳绕过。根因：去重键过严（标题/行号派生的精确指纹），缺语义级归并。与存量关系：与 11-29 积压条目互补——该条解决『修不了』，本条解决『账本虚增』；与 12-01 条目『解锁后必须以 items.jsonl 现值重算』的约束同向——先归并去重，现值才可信。结论：机制小、收益直接（止住虚增、让积压计数反映真实缺陷数），可支撑框架侧 SPEC 立项。
  - 建议：SPEC 提案（框架侧）：评审车道入库前加语义去重——新发现与同文件 open 条目做相似度裁决（LLM judge 或嵌入比对，行号漂移 ±N 行内视为同位点候选），命中则更新既有条目的 last_seen/occurrence 计数并保留最重严重级别，不再插新行。

## 2026-12-03

- 自上次自省以来无 SPEC 活动，跳过自省。

## 2026-12-06

- 自上次自省以来无 SPEC 活动，跳过自省。

## 2026-12-07

- 自上次自省以来无 SPEC 活动，跳过自省。

## 2026-12-08

- 自上次自省以来无 SPEC 活动，跳过自省。

## 2026-12-09

- 自上次自省以来无 SPEC 活动，跳过自省。

## 2026-12-10

- 自上次自省以来无 SPEC 活动，跳过自省。

## 2026-12-11

- 自上次自省以来无 SPEC 活动，跳过自省。

## 2026-12-12

### 浪费
- **评审 run 单次 API 停滞 183.5 秒，占墙钟 83.7%**
  - 自进化：问题成立 / 建议合理 / — 不需要
  - 影响：本窗唯一的周期代码评审 run（code-review 车道，自动审查代码并入库发现项）219.3 秒墙钟里约 84% 是一次 API 往返的纯空转等待——单次 183.5 秒，剔除非停滞耗时后该 run 约 36 秒即可完成；run 成功收尾无产出损失，属过程性等待浪费。
  - 证据：告警 a856dc75ae4d（run_stall_budget_warning，单 run API 停滞累计越线的 warning 信号，窗内唯一 warning 级）；fenixd.log 行 8725-8727：round #2 单次停滞 183.5s（provider bigmodel.cn）、3 轮 API 往返中位 5.0s/max 183.5s/stall_wall=83.7%；run_metrics（框架逐 run 成本与延迟汇总行）wallclock_seconds=219.32、stall_total=183.53、cost_usd=0.927。
  - 调查评估：在周期评审收尾对账时暴露。已核实：停滞数字逐项回源 fenixd.log 8725-8727 原始汇总行与告警 evidence，两处一致；全程 provider 为 bigmodel.cn@glm-5.3-flash，日志无 provider switched / in-place retry 痕迹——单次慢往返后正常返回，run 成功，属自愈型单发。根因：与 11-28 既有条目「API 停滞无换道机制」立项的是同一形态——慢流无错误返回、不在既有 429 换道触发条件内；停滞自身的服务端降级 vs 本地网络两假说该条目已按「未定」处理，本窗单样本不足以推进裁决。与存量工作关系：11-28 提案（✓值得立项·待处理）至今未落地（spec/changes/ 仅 website-home-primary-pages、archive 为空），本条为复发确认，不重复立项。结论：单次 3 分钟级等待规模小，真正的敞口是停滞换道缺口仍在。
  - 建议：不另立项：该告警按其自身语义（success 终态不影响累计档、过程性浪费面留痕）作日摘要证据即可。若未来 7 日窗内同型「单次停滞>120s 且占墙钟>50%」复发 ≥3 次，按 11-28 既有提案（单次停滞 300 秒阈值触发向 escalation chain 后候选换道、带防抖）推进落地。

- **评审积压 54→65 条零消费，fix 车道 blocked 满 14 天**
  - 自进化：问题成立 / 建议部分合理 / — 不需要
  - 影响：周期代码评审本窗花 0.93 美元对本周网站变更产出 11 条新发现（7 minor + 4 info，全部落在 build_site.py），但自动修复消费方持续阻塞——积压账本 54→65 条、零修复，critical 级发现自 11-29 入列已滞留约 13 天；复发敞口：裁决不落地则每次源码变更触发的评审都继续向无消费方的账本入库（历史实测每轮 1.2-1.7 美元）。
  - 证据：run code-review-1797008592 终态 cost_usd=0.927，fenixd.log 8730 行「周期审查完成 inserted=11, fixed=0」；items.jsonl（评审发现清单）12-12 01:06 被重写为 65 条（critical 2/major 4/minor 41/info 18），与 12-02 存量 54 条（critical 2/major 4/minor 34/info 14）逐档相加吻合（minor+7、info+4=本次 inserted）；fix-progress.json（修复车道进度快照）mtime 停在 11-28 02:37，phase=blocked、reason=regression_section_missing、total=17/done=0；verify.yaml 行 10 头注确认 regression 段系有意省略（项目无测试体系）。
  - 调查评估：在周期评审与修复车道（code-fix，评审发现的自动修复车道）对账时暴露。已核实事实：积压算术逐档吻合；fix 车道阻塞快照 14 天未动；阻塞根因为 verify.yaml 无 regression 段而派批守卫 fail-closed、无测试体系豁免通道未落地——11-28/11-29 既有条目已立项并升级人工三选一（停用车道/补最小测试体系/框架豁免口）。本窗新增两点：其一，评审空窗 9 天（12-03~12-11 runs 归档无任何 code-review run）后随源码变更恢复——审查窗口机制 compute_window（审查范围自上次评审时点起算，spec/.fenix 目录不入窗）与两笔人工提交刚改动的 build_site.py 吻合，本次 11 条发现落在真实新变更上，检测本身有效而非空烧；其二，旧升级告警已随台账滚动出窗（admin_alerts.json 现存 18 条仅覆盖 12-06 起），当时的人工裁决是否收口无法从台账追溯、未核实——但 fix-progress.json 阻塞快照未动证明消费侧仍未解锁。与存量工作关系：本条为 11-29 评审积压条目的第 4 次恶化重述（前次 12-02），出口仍在既有三选一裁决内，不另立项。结论：评审侧无过错且本次产出有真实检测价值，浪费在 65 条账本零消费。
  - 建议：维持既有出口：人工对 verify_regression_missing（回归契约缺失信号）的三选一尽快裁决落地；解锁后修复批次 MUST 以 items.jsonl 现值 65 条重算（禁用 fix-progress.json 的 total=17 旧快照，12-01 条目约束继续有效），分诊按「产品交付物优先于原型归档产物」调权。

- **散件信号再发 3 条，tmp-build ignore 修复 13 天未执行**
  - 自进化：问题成立 / 建议合理 / — 不需要
  - 影响：site/.tmp-build（build_site.py 构建期临时目录，构建结束即删）每轮本地构建验收都重新触发散件首现信号——本窗 2 个构建循环复发 3 条（单循环内 2 分钟连发 2 条），零直接成本（info 级只提示、不唤起处置）但持续污染信号通道；复发敞口：注册表随目录消失复位，此后每次构建验收都重复 1-3 条。
  - 证据：告警 df27103b4622（12-11 17:15 本地，18 entry/6052229 字节）、05cd7f7a12ca 与 77fa3516d250（12-12 00:10/00:12 本地，18 entry/6067835 字节，间隔 2 分钟），均为 maintree_untracked_stray_first_sight（主树未跟踪散件首现提示，info 级）；三条时刻分别紧贴 17:18 与 00:24 两笔提交的构建验收窗口；.gitignore 行 25-31 仅盖 site/dist/ 与 .site-cache/（且两段内容重复），无 site/.tmp-build/；stray_untracked_registry.json 的 first_sight_dirs 现已复位为空（目录不存在即复位）。
  - 调查评估：在信号通道对账时暴露。已核实事实：三条信号 ID、时刻、体积逐条回源 admin_alerts.json；目录现不存在、注册表已复位——按信号自身语义「目录消失复位后再现视为新首现」，临时目录建-删生命周期注定每轮构建重报（00:10/00:12 同体积双报为同一验收循环内建-删-建被两个盘点周期分别捕获，逐行机理未核实，只下形态层结论）。与存量工作关系：11-29 条目「散件 gitignore 草案生成后无执行通道」与 11-30 条目建议③均已点名 site/.tmp-build 应补 ignore 且自进化判定为接受，13 天未执行——本条为复发确认，不重复立项。结论：一行 .gitignore 即可永久消音，缺口纯粹在「已接受提案的执行环节」。
  - 建议：执行既已接受的修复：.gitignore 追加 site/.tmp-build/（顺带合并行 25-31 的重复段落）；属人工/维护批一分钟动作，无需 SPEC。

### 失误
- （当日无）

### 可改进
- **【跟踪项】主树散件 WIP 同文件第 2 度 commit_stray_wip（原型修订轮次直改主树不入分支）**
  - 载体：本条目（admin 处置 run admin-fenixd-website-1797054883；铁律 10 evo-recurring-stray-remediation 根治二选一中选「挂显式跟踪项」）。复查时机：下次同文件集（specs/website-home-primary-pages/prototype/ 五页 + tools/agents/inject_agents.py）再发 maintree_stray_wip_stale 时。
  - 形态：原型修订工作流每轮直改主树后闲置，30 分钟宽限后升级告警，admin 只能逐轮提交收编——12-12 一日内已两度（d5ffc0f 第三轮 / 本轮第四轮）。改动为手写源文件（原型=UI 真相源），非构建生成物，untrack 反破坏仓库，故不适用 untrack_stray_wip。
  - 系统性出路（供人工裁决）：原型修订轮收尾应由该车道轮末自行提交，而非依赖 admin 滞后收编；若同文件集第 3 度触发，建议固化「原型修订轮末自动 commit」约定于该车道编排。
  - 【第 3 度复查记录 2026-12-12】复查时机已到：同文件集第 3 度 maintree_stray_wip_stale（first_seen 2026-12-12T09:23:50Z，指纹 ae2d46669f8e6dd1，admin run admin-fenixd-website-1797069288）按 commit_stray_wip 收编为 b93ff6d（第五轮精调：logo 尺寸校准 26px→32.5px + lockup SVG 重制 + agent-more 贴底对齐）。复查结论：① untrack 复核维持不适用（原型=手写 UI 真相源，非生成物）；② 一日三度收编（d5ffc0f/6bbb688/b93ff6d）实证该形态为确定性复发，跟踪项第 3 度触发即按约定升级为人工裁决项——系统性出路（原型修订车道轮末自动 commit 约定，改动落点在 fenixd 框架的 prototype 车道编排而非本仓库）超出 admin 车道维护权限，不代行落地，处置记录已携 suggested_choice 建议注册表演进「固化轮末自动 commit / 或人工裁决该车道直改主树为合法形态免升级」；③ 若人工裁决前第 4 度触发，admin 继续按 commit_stray_wip 收编（改动为有效精调，无丢弃风险）。

## 2026-12-13

### 浪费
- **评审积压涨至85条零消费，新增major滞留生产构建脚本**
  - 影响：周期代码评审本窗对当日19笔网站提交产出20条新发现（major +1、minor +18、info +1），评审积压账本（code-review车道跨轮累计的发现清单items.jsonl）从65条涨到85条、零修复——自动修复消费方code-fix车道（评审发现的自动修复车道）已阻塞第15天；复发敞口：修复裁决不落地，此后每次源码变更触发的评审都继续向无消费方的账本入库（历史实测每轮1.2-1.7美元）。
  - 证据：run code-review-1797095097（本窗唯一周期评审run，284.4秒/28 turns，成本字段本轮缺失未核实）于12-13 01:09本地重写items.jsonl为85条（critical 2/major 5/minor 59/info 19），其中first_seen_at=2026-12-12的20条为本窗新增；修复车道进度快照fix-progress.json（记录阻塞原因与批进度的文件）mtime实测仍停在11-28 02:37（phase=blocked、total=17、done=0、reason=regression_section_missing）；新增major为build_site.py:315「markdown图片语法![alt](src)未实现，帮助文档截图在站内渲染为!+链接而非图片」。
  - 调查评估：在周期code-review（自动代码评审）售后维护批中暴露。已核实：85条按severity分档与前值65条（2/4/41/18）逐档相加吻合、新增20条逐条回源first_seen_at，新增major内容经items.jsonl原文核实且落在产品交付物build_site.py上。根因未变：verify.yaml（验证契约）的regression段自11-27起有意省略（项目无测试体系），派批守卫fail-closed且无「无测试体系」豁免口，11-28/11-29既有条目已立项并升级人工三选一（停用车道/补最小测试体系/框架豁免口），至今未裁决。与存量关系：本条为评审积压条目家族（11-29→12-01→12-02→12-12）第5次恶化重述，出口仍在既有三选一裁决内，不另立项。结论：新增major落在产品交付物上，按12-02已蒸馏的「产品交付物优先于原型归档产物」分诊调权规则值得提级处理。
  - 建议：维持既有出口：人工对回归契约三选一尽快裁决；解锁后修复批次以items.jsonl现值85条重算（禁用fix-progress.json的total=17旧快照）；build_site.py:315图片语法缺陷可不等车道解锁，随下一次website变更批人工顺带修复。

- **评审run单次API停滞162秒占墙钟57%，同型再度复发**
  - 影响：本窗唯一周期评审run的284.4秒墙钟里162.1秒是一次API往返的纯空转等待（占57.0%，发生在第7轮），run成功收尾无产出损失，属过程性等待；该「单次停滞>120秒且占墙钟>50%」形态是12-12观察规则设立后的第1度复发，距「7日窗内复发≥3次则推进换道立项」的触发线尚余2次。
  - 证据：告警829d2512f71b（run_stall_budget_warning，单run API停滞累计越线的warning信号）：stall_total=162.1秒/墙钟284.4秒/占比57.0%/rounds=12/stalls=1；run_metrics（框架逐run成本与延迟汇总行）stall_details实测：round 7单次162.13秒、request_bytes≈258KB；run transcript无provider switched/in-place retry/gave up痕迹（grep计数0），停滞轮逐轮provider未留痕、不裁定。
  - 调查评估：在周期评审收尾对账时暴露。已核实：停滞数字逐项回源run_metrics原始行与告警evidence，两处一致；单次慢往返后正常返回、成功终态，属自愈型单发，全程无换道。根因：与11-28「API停滞无换道机制」既有立项同一形态——慢流无错误返回、不在既有429换道触发条件内；停滞自身的服务端降级vs本地网络两假说维持「未定」。与存量关系：12-12既有条目已为同型立规并判定「不另立项」，本条为其计数+1的复发确认，不重复立项。结论：单次约2.7分钟规模小，真正敞口是停滞换道缺口仍未落地且计数在积累。
  - 建议：按12-12既有规则继续观察计数；若7日窗内第3次复发，即按11-28既有提案推进框架侧立项「单次停滞超阈值向escalation chain（车道候选换道环）后候选换道，与429同路径、带防抖」。

### 失误
- **/tmp调试模块依赖随收编提交入主树，CI部署构建失败一次**
  - 影响：推送main触发的Deploy GitHub Pages工作流本窗失败一次（run 48940374152，本地14:13，15秒即败）：构建链脚本tools/agents/inject_agents.py依赖仅存在于本机/tmp的调试模块i18nlib，干净环境的CI必然ImportError；797564d的内容部署延迟约4.5分钟（14:17修复提交c48c148转绿，run 48940755194 success）。
  - 证据：gh run list实测：06:13:15Z「第三轮定稿」failure（15s）→06:17:35Z「修复CI构建失败」success；c48c148 diff删除sys.path.insert(0, "/tmp"); import i18nlib，代之以33行内联_i18n_span（括号配对定位PROTO_I18N字典）；git log -S证实该/tmp依赖由散件收编提交d5ffc0f（本地11:45）引入，该提交9文件/631行，含3个此前从未入库的全新工具文件（tools/agents/__init__.py、agents_data.py 142行、inject_agents.py 294行）。
  - 调查评估：在当日19笔网站提交的推送与CI验证环节暴露。已核实时间线：/tmp依赖先随d5ffc0f进入主树（admin处置run 1797047081按commit_stray_wip即散件WIP原样保真收编裁决选项，把工作区WIP连同3个全新未验证工具文件一并提交；transcript实测该run仅Write过处置JSON、对tools/目录只读+git add，故/tmp import来源于收编前的工作区WIP本身），14:13随「第三轮定稿」一并推送即败，4分钟修复。根因两层：①一次性失误——会话scratch调试代码（依赖仓外/tmp状态）写进了会被推送的构建链脚本，且本地冒烟必然测不出（本机/tmp文件存在，只有干净机器的CI能暴露仓外依赖）；②commit_stray_wip收编按设计原样保真、无任何质量门，全新工具文件经此通道直上main零校验点。与存量关系：无在飞SPEC相关；12-12散件跟踪项管「收编必要性」，本条是「收编内容质量」的新缺口面，互补不重复。结论：单发失误、爆炸半径小（部署延迟4.5分钟），但收编通道今后仍会扫入新scratch文件，复发敞口存在。
  - 建议：①约定构建链脚本（inject_agents.py/build_site.py）推送前做导入级冒烟并grep仓外路径依赖（sys.path.insert、/tmp字面量）；②与散件跟踪项的人工裁决合并处理：收编含全新工具文件时处置run先跑一次导入冒烟再收编，把「无仓外路径依赖」列为收编前自检项。

- **管理员自行收编后又声明choice致双重执行误报ERROR**
  - 影响：本窗全部3条ERROR日志（UTC 03:46/05:56/09:58）为同一误报形态：3个管理员处置run先自行git提交收编了散件WIP，收尾又声明choice_id=commit_stray_wip（交框架执行器一键提交的裁决选项），执行器复跑时清单内文件已全部提交、以「清单陈旧」口径记ERROR；同一处置在台账各落result=failed与result=resolved两条自相矛盾记录——业务结果无损（空提交守卫正确），损失在ERROR通道与审计台账语义被污染。
  - 证据：fenixd.log三条ERROR（choice_id=commit_stray_wip，文案「信号清单内文件已全部不在当刻工作区改动中……不产生空提交」）与d5ffc0f/6bbb688/b93ff6d三笔收编提交时刻各仅差24/29/70秒；admin_alerts.json同一信号各落failed记录（id 3141179c0f6b/34c4e8505c33/3f59311ba0c9）与resolved且error=「choice 执行未生效」记录（id 07ce6e957934/204c0d0de272/7cb27271f32c）；run 1797047081 transcript实测Bash调用「git add build_site.py specs/...」后声明choice；对照组run 1797073789处置摘要自述「按11-30双重执行事故教训（todo.md 128条），本次只声明不手工git commit，hash由执行器回填」→双记录均resolved、零ERROR。
  - 调查评估：在maintree_stray_wip_stale（主树tracked散件改动滞留告警）处置中暴露。已核实：ERROR与自行提交的先后时刻差、failed/resolved记录对、第4个run的守约自述均逐项回源。12-01既有条目曾对同型ERROR两假说并存（A：管理员违反契约自行执行后再声明；B：契约允许双做而执行器缺幂等对账）——本窗构成自然实验并裁决假说A：唯一「只声明不手工执行」的处置干净收口，其余三例全部复跑报错，即12-01建议的人工侧纪律一旦被遵守ERROR即消失。同时暴露制度化缺口：第4个run守约仅因其自行翻读了todo.md历史教训，纪律未写进处置手册或裁决选项文案，后续处置run未读到即复发；12-01建议的执行器侧幂等对账（框架侧）仍未落地。与存量关系：本条为12-01既有失误条目的恶化段（+3次复发）并附假说裁决新证据，不另立项。结论：根因可确定性归因（自然实验+transcript工具调用双证据），修复路径明确但两侧均未落地。
  - 建议：①框架侧维持12-01双建议：执行器对「清单文件已被本run窗口内提交覆盖」记成功语义、ERROR文案区分「清单陈旧」与「已由处置自行落地」，并在administrator手册写明「自行执行与声明choice二选一」；②本仓侧立即可做：在项目副本裁决注册表.fenix/core/dashboard/data/adjudication_choices.py（commit_stray_wip选项定义于其192行附近）的选项描述里附一句「若已自行git提交请勿再声明本选项」。

### 可改进
- **散件WIP一日4度收编，系统性出路仍待人工裁决**
  - 影响：主树tracked散件WIP（超30分钟宽限无人认领的未提交改动）同文件集本窗一日4度触发升级并各唤起一个管理员处置run：4 run合计约518秒墙钟/78 turns，产出4笔收编提交（d5ffc0f/6bbb688/b93ff6d/3e7bf30，均为有效原型精调无丢弃）；复发敞口：原型修订每轮在主树停留超30分钟即重演「信号→升级→处置run」全套（单套实测91-197秒），人工裁决不落地则下一轮原型精调继续触发。
  - 证据：4条maintree_stray_wip_stale信号（id a0eae580d9a3 03:43Z/a3b9b547c038 05:53Z/48906964aedd 09:54Z/47ccdfd88a41 11:09Z）→4个处置run（admin-fenixd-website-1797047081/1797054883/1797069288/1797073789，墙钟91.1/132.2/197.3/97.1秒，turns 22/18/25/13）→4笔提交（本地11:45/13:56/17:56/19:11）；第3度复查记录已按12-12跟踪项预案落盘，第4度（3e7bf30）按预案「admin继续按commit_stray_wip收编」执行。
  - 调查评估：在原型修订车道（fenix-prototype交互会话直改主树、不经框架实现分支）连续多轮精调后暴露。已核实：信号、run、提交三链逐对齐，改动集为五页原型HTML+构建脚本（手写UI真相源），untrack出路维持不适用。根因（跟踪项已蒸馏）：原型修订轮直改主树后停留超30分钟宽限，归因机制对非框架车道零命中即判无主；系统性出路（原型车道轮末自动commit约定）落点在fenixd框架的prototype车道编排，超出本仓admin车道权限，第3度处置已携suggested_choice升级人工裁决。与存量关系：本条为12-12既有跟踪项的恶化重述（第4度兑现预案），出口仍在既有人工裁决内，不另立项。结论：按预案运转无损失，敞口收敛的唯一路径是人工裁决落地。
  - 建议：人工对第3度处置留痕的suggested_choice尽快二选一（固化原型车道轮末自动commit/或声明该车道直改主树为合法形态免升级）；裁决前admin继续按跟踪项预案收编。
