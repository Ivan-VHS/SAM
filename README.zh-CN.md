# SAM — Safe Auto-Merge

<!-- README_LANGUAGE_SWITCHER -->
**语言：** [English](README.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md) · [Українська](README.uk.md)
<!-- /README_LANGUAGE_SWITCHER -->
> 项目总览：[Ivan-VHS 项目组合索引](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_PORTFOLIO_INDEX.md).

![SAM — Ivan-VHS portfolio hero](docs/uiux/hero.svg)

**IVAN-VHS / IMPERIAL NOIR & GLASS.** 本项目采用统一的作品集视觉外壳，同时保留 SAM 明确的合并策略、审批门槛和仓库安全边界。[作品集品牌规范](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_PORTFOLIO_BRAND_STANDARD_V1.md)。

**多语言策略与合并队列控制系统。**

SAM 协调 pull request 资格判断、预演队列规划以及仓库级 auto-merge。统一策略契约映射到 C#、TypeScript、Go、Rust、Kotlin、Swift、PHP、SQL、Bash、Lua、Zig、Haskell、Erlang 和 Reaper。Malbolge 作为晦涩语言的 sentinel 教育/归档文件保留，不用于生产策略执行。

## 运行模型

- **Reaper** 是规范且易读的策略契约。
- **GitHub / Bash adapter** 执行真实仓库查询，并通过 gh 请求 GitHub auto-merge；它不会调用立即合并命令。
- **各语言 adapter** 实现相同的资格判断，并独立测试。
- **Go / Rust / TypeScript** 承载队列和受影响依赖图规划原语。
- **SQL** 保存仓库目标和合并尝试，并施加幂等性与审计约束。
- **Malbolge** 仅用于归档/教育，不会被合并 worker 加载。

这些语言是互补的实现层，而不是十五个相互竞争的合并控制器。只有 GitHub adapter 会产生网络副作用。

## 规范合并门禁

只有满足以下全部条件，PR 才能进入队列：

1. PR 处于 open 状态且不是 draft。
2. 标题遵循 SAM 使用的 Conventional Commits 格式。
3. 必需 CI 检查均存在且成功。
4. 达到要求的人工批准数量（默认一个）。
5. review 讨论线程均已解决。
6. PR 明确选择启用 auto-merge。
7. 不存在阻止合并的标签。
8. GitHub 根据仓库规则和合并队列策略接受请求。

当 review 或检查数据缺失、等待中、失败、取消、跳过或存在歧义时，fleet adapter 会 fail-closed。它只请求 **auto-merge**；只有仓库自身要求全部满足后，GitHub 才执行最终合并。

## 仓库设置（已核验）

当前 Ivan-VHS/SAM 仓库设置报告：

| 设置 | 当前值 |
|---|---|
| GitHub auto-merge | 已启用 |
| Merge commit | 允许 |
| Squash merge | 允许 |
| Rebase merge | 允许 |
| Update branch | 允许 |
| main 保护标志 | false |
| 活动仓库 ruleset | SAM，目标为所有分支 |
| ruleset 中的规则 | 无 |
| Non-fast-forward 限制 | 未配置 |

由于 main 未受保护，且活动 ruleset 不包含 non_fast_forward 规则，GitHub 当前允许 force-push。SAM 的 Reaper 策略现已表达相同许可。本项目和 fleet auto-merge worker 都不会执行 force-push。

Force-push 是仓库权限，不是合并策略。它会替换分支历史，应谨慎使用。auto-merge 不需要 force-push，也不会绕过检查或 review。

## 语言实现布局

| 语言 | 实现层 | 验证 |
|---|---|---|
| C# | 风险分类与合并门禁 | .NET 8 控制台契约测试 |
| TypeScript | 门禁决策与预演队列规划 | TypeScript 编译 + Node 测试 |
| Go | 队列门禁和批量二分 | go test |
| Rust | 门禁决策与反向依赖图 | cargo test |
| Kotlin | PR 生命周期状态机和门禁 | Kotlin/JVM contract runner |
| Swift | ruleset / 队列策略评估器 | swiftc contract runner |
| PHP | webhook 资格仲裁器 | PHP CLI contract test |
| SQL | PostgreSQL 目标与合并尝试 schema | PostgreSQL schema smoke test |
| Bash | GitHub CLI fleet auto-merge adapter | Shell 语法与 dry-run 测试 |
| Lua | 有界 token-bucket rate limiter | Lua unit test |
| Zig | 固定容量的预演 slot 调度器 | zig test |
| Haskell | 纯队列门禁谓词 | GHC contract runner |
| Erlang | 隔离的合并 slot worker | erlc + EUnit |
| Malbolge | Sentinel 源码文件 | 静态编码检查；CI 从不执行 |
| Reaper | 规范策略契约 | Reaper reference CLI --check |

## 快速开始

运行当前机器已安装工具链所对应的测试：

~~~sh
make test-go
make test-rust
make test-ts
make test-csharp
make test-php
make test-sql
make test-bash
make test-lua
make test-zig
make test-haskell
make test-erlang
make test-swift
make test-kotlin
~~~

对已配置的仓库 fleet 执行 dry-run（需要 gh、jq 和已认证的 GitHub 访问）：

~~~sh
DRY_RUN=1 bash scripts/fleet_automerge.sh .github/federation-repos.json
~~~

安装 Reaper 包后验证策略：

~~~sh
python -m reaper --check policy/merge_queue_policy.rpr
~~~

## 配置

- .github/federation-repos.json：SAM 可以检查的明确仓库 allow-list。
- policy/merge_queue_policy.rpr：规范队列和 force-push 策略。
- contracts/merge_gate.v1.json：跨语言策略常量和共享案例。
- sql/merge_queue_schema.sql：目标状态与幂等合并尝试收据。

SAM 不会从不可信 PR 文本接受仓库名称、合并方式或目标分支。外部操作要求显式配置仓库并通过策略评估。

## 安全边界

- Fleet 脚本从不在没有 --auto 的情况下使用 gh pr merge。
- 它不会添加绕过标签，也不会禁用仓库规则。
- 它不会 force-push、删除分支、改写标签或更改分支保护。
- 请求 auto-merge 前必须有人类批准，并且成功检查集合不能为空。
- 凭证缺失、配置格式错误、API 故障、检查套件缺失或状态模糊都意味着失败/跳过，而不是授权。
- Malbolge 不会由 CI 执行；它是隔离的源码文件。

## Neuro 控制平面（RVoid 与项目集成）

SAM 集成了 RVoid/Reaper、Pytyliki、DAK、Kaskad、VentuSample、OPlague 的自有工作，以及 MEMENTO 的 local-first 约束。完整采用映射见 [NEURO_INTEGRATION_MAP.md](neuro/docs/NEURO_INTEGRATION_MAP.md)；复制源码的来源与许可证边界见 [UPSTREAM_COMPONENTS.md](neuro/UPSTREAM_COMPONENTS.md)，精确源 blob 固定信息见 [UPSTREAM_MANIFEST.json](neuro/UPSTREAM_MANIFEST.json)。

### 已实现层

- **RVoid 路由规划：**provider registry、能力/模态匹配、默认仅本地模式、显式远程同意、已验证的远程信任、上下文/token 预算和确定性优先级选择。Go 和 TypeScript 提供可执行 router；规范 Reaper 源码和 fixtures 保存在 neuro/reaper/。
- **原生 dense runtime：**集成了 Pytyliki 的 C11 Sokk / Above AL / Jumpju / Diogo / Ghostery / SELITOL 实现及回归测试。支持有界 dense feed-forward inference、可选单步 SGD、batch inference、隐私策略验证和 federation metadata/quorum validation。关联的 memory arena 提供类型化视图、检查切片、有界分配和安全擦除原语。
- **Transformer 描述符：**包含 RVoid decoder-only Transformer v1 契约（RMSNorm、RoPE、GQA、SwiGLU）和参数估算器。它们验证架构及 artifact 元数据，但不加载权重，也不执行 Transformer inference。
- **认知/证据操作：**Rust 实现有界数值特征提取、类型化组合、基于证据的推断、将模型预测视为假设，以及由反例驱动的追加式修订。Reaper 的 Kontexa 模块增加 Structural Shield、语义文档分块、上下文图、术语表/数值 QA、确定性 motif 时间线和启发式节奏/韵律信号。可选 provider adapter 不会自动调用，需要单独获准的 host route。Kaskad AXIOM 和 Vyunenko 参考仍是明确的研究规范。K3-ETM-25 和 K3-ETM-114 仅保留为研究登记表和生命周期计划；2,850 阶段快照记录已证明、实现或独立审查的模型数量为零。Reaper 的 NeuroC 作为只读神经数据契约导入：仅 inspect/plan/simulate，不包含 execute mode、host dispatch 或神经写入/刺激。
- **记忆账本：**Go 和 PostgreSQL 只保存不透明的本地 payload 引用、哈希、来源、用途和到期时间。存储前，可信本地 MemoryConsentVerifier 必须验证明确的同意收据。撤销/过期会生成 tombstone 和 payload 删除请求；只有可信本地 storage adapter 确认后，才声称物理删除完成。
- **领域策略：**Reaper fixtures 覆盖 DAK user-mode 神经准入、Pytyliki 只读神经能力建议、VentuSample 仅 worker 离线音频处理、OPlague 本地只读设备证据，以及 Banka NeuroC 仅元数据准入（inspect/plan/simulate，不执行、不神经写入、不 host dispatch）。

### 运行原生 neuro 测试

~~~sh
bash scripts/test_neuro_native.sh
~~~

完整矩阵还会在 .github/workflows/polyglot-contracts.yml 中运行 C11、Go、Rust、TypeScript、SQL、Kontexa 认知/文档/provider 测试、JSON Schema/provenance、K3 成熟度检查以及 Reaper neural/NeuroC fixtures。本地检查：

~~~sh
python scripts/validate_neuro_contracts.py
PYTHONPATH=neuro python -m unittest discover -s neuro/tests -p 'test_kontexa*.py' -v
~~~

### 成熟度与安全边界

SAM 不包含已训练的 RVoid 权重、tokenizer、可执行 Transformer tensor runtime、GPU backend、多模态 foundation model 或安全的联邦权重聚合传输。Pytyliki 的 C11 代码是有界 dense 网络 runtime，不是 Transformer。SELITOL 仅验证 peer 元数据；Ghostery 是策略门禁，不是操作系统沙箱。Kaskad 的认知术语描述的是对类型化数据和证据执行的计算操作，不是人类意识。工具调用只是提议，必须由单独授权的可信 host adapter 执行。远程 inference、telemetry、记忆持久化和训练均保持禁用，除非明确的版本化契约和可信 adapter 允许启用。

## 新手资源

- [入门指南](GETTING_STARTED.zh-CN.md)
- [常见问题](FAQ.zh-CN.md)

## 仓库工程完整性
项目 0→100 验收地图见[工程完整性配置](docs/REPOSITORY_ENGINEERING_COMPLETENESS_V1.md)。路径与工作流机器契约见[repository-completeness.v1.json](repository-completeness.v1.json)。运行 `python tools/verify_repository_completeness.py` 进行检查。

## Neuro 测试矩阵与实现成熟度

运行原生 neuro 测试：

```sh
bash scripts/test_neuro_native.sh
```

完整矩阵还覆盖 C11、Go、Rust、TypeScript、SQL、Kontexa cognition/document/provider 测试、JSON Schema 与来源校验、K3 成熟度检查，以及 Reaper neural/NeuroC fixtures。可执行本地合同检查：

```sh
python scripts/validate_neuro_contracts.py
PYTHONPATH=neuro python -m unittest discover -s neuro/tests -p 'test_kontexa*.py' -v
```

SAM 不包含已训练的 RVoid 权重、tokenizer、可执行 Transformer tensor runtime、GPU backend、多模态基础模型或安全的联邦权重聚合传输。Pytyliki C11 部分是有界 dense-network runtime，不是 Transformer；SELITOL 只校验 peer metadata，Ghostery 是策略门，不是操作系统 sandbox。Kaskad 的认知术语描述对类型化数据和证据的计算操作，不代表人类意识。工具调用是提案，必须由单独授权的可信 host adapter 执行。除非显式版本化契约与可信 adapter 授权，否则远程推理、遥测、持久化记忆和训练保持禁用。

## MEMENTO × Ynifed 集成

SAM 提供统一的上下文与决策桥，同时保留产品边界：

- **MEMENTO** 提供类型化 RIFT 记录、生命周期、本地快照、历史记录和恢复。
- **Ynifed** 提供决策档案、YNI 仓库图、YNQ/NQL 契约、证据来源和证明结果。
- **SAM** 验证上下文记录、决策与共享证据之间的链接；Control Center 展示能力成熟度和来源契约。

打开 [MEMENTO × Ynifed 能力界面](control-center/index.html#integrations)，或查看[集成架构](docs/integrations/MEMENTO_YNIFED_BRIDGE.md)。桥接契约为[版本化 JSON](contracts/memento_ynifed_bridge.v1.json)，Go 一致性测试位于 `cmd/mq-orchestrator/internal/knowledgebridge`。

当前 Go bridge 是纯校验器，尚不提供认证 CRUD endpoint、远端 peer transport、cloud sync、Z3 solver 或完整 MEMENTO/Ynifed 应用的持久化 adapter。SAM memory ledger 是独立的 local-first metadata adapter，不保存 MEMENTO payload 字节。

## 仓库集群控制与应用合并

SAM 是 Ivan-VHS 仓库集群的规范控制平面。各项目调用可复用的 GitHub Actions 契约，同时保留自己的原生构建和测试 workflow。

```sh
python -m pip install PyYAML==6.0.2
python tools/samctl.py verify --repo ../Pytyliki
python tools/samctl.py audit --repo ../Reaper --format json
python tools/samctl.py fleet list
python tools/samctl.py fleet dry-run
```

也可使用 `make sam-verify`、`make sam-audit`、`make fleet-list` 或 `make fleet-dry`。真实队列请求需要显式确认：`python tools/samctl.py fleet request --confirm`。

fleet adapter 只请求 GitHub auto-merge，绝不立即 merge、force-push、重写分支或绕过保护规则。PR 必须带有配置的 `automerge` label、目标分支必须在 allow-list 内、标题遵循 Conventional Commits、当前 head SHA 获得人工批准、所有 review thread 已解决、每项检查均成功，并通过指定 SAM workflow contract。默认拒绝 fork PR 和阻塞标签。最终合并仍由 GitHub 根据仓库规则决定。

可复用 workflow 检查 YAML 结构和 workflow 漂移，但不会取代各项目自己的 build、test、sanitizer、native toolchain 或 release qualification。

## 便携应用与跨仓库安装

SAM 以 **SAM Ecosystem App** 形式分发：一个可下载的源码应用，包含 SAM control plane、本地 Control Center、合并策略工作台，以及 MEMENTO/Ynifed 的版本化注册契约。

- [standalone release workflow](.github/workflows/standalone-release.yml) 从精确源码 commit 创建 ZIP 和 TAR.GZ，并附加到 `sam-v*` release。
- 安装器与模块清单位于 [distribution/standalone/](distribution/standalone/)。
- 将 SAM 安装到现有 Git checkout：`python distribution/standalone/install.py --repo ../YourProject`。
- 模块注册默认关闭。安装器创建只读、固定到已审阅 SAM commit 的可复用 GitHub Actions workflow，以及本地 `.sam/modules.v1.json` registry；不会写入凭据、修改仓库设置或 push 文件。
- MEMENTO 的 SAM 侧本地 metadata ledger 已包含；payload storage 仍属于本地可信 host adapter。Ynifed 当前是集成契约，不是随包提供的可执行 runtime。

本地应用可通过 `python sam_app.py` 启动，Control Center 仅监听 loopback。安装、验证和成熟度边界见[便携发行指南](distribution/standalone/README.md)。

## 视觉系统与 Native interop

SAM 使用 [COMMERCIAL 66 色彩系统](design-system/COMMERCIAL_66_COLOR_SYSTEM_V1.md) 和[机器可读 token](design-system/commercial-66.json)。视觉比例目标为 60% 中性表面、25% 结构对比、10% 主强调色、5% 辅助/状态强调色。SAM 品牌强调色为 Trust Blue（`#3975A8`）。CI、review、queue 和安全状态保留明确的状态颜色与文字标签。

可选 Native interop 模块：[ABI、构建说明和项目边界](modules/polyglot-native/README.md)、[C ABI header](modules/polyglot-native/include/ivhs_polyglot.h)、[smoke test](modules/polyglot-native/tests/polyglot_smoke.c)。

## 产品核心审计

[PRODUCT_CORE_AUDIT_V1.json](product-core/PRODUCT_CORE_AUDIT_V1.json) 记录选定主应用模块、观察到的实现状态、源码路径和产品化门槛。该清单是审计后的选择与集成契约；状态标签不代表 runtime 或 release 已验证。
