# SAM：本地生态系统控制中心

<!-- README_LANGUAGE_SWITCHER -->
**语言：** [English](README.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md) · [Українська](README.uk.md)
<!-- /README_LANGUAGE_SWITCHER -->
> 项目总览：[Ivan-VHS 项目组合索引](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_PORTFOLIO_INDEX.md).

[English](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · **简体中文**

## SAM 提供的功能

- 用于内置浏览器工作台的本地 Control Center。
- 用于验证、审计和环境诊断的命令行界面。
- 对配置的仓库集合执行清单检查、审计和 dry-run 操作。
- 根据仓库本地配置检查工作流与策略。
- 生成结构化报告，以便追踪仓库状态和交付决策。

## 仅限本机的桌面模式

在仓库根目录启动 Control Center：

~~~bash
python sam_app.py
~~~

默认情况下，SAM 只绑定到 127.0.0.1 loopback 接口的 4170 端口，并可在浏览器中打开本地界面。它不会将控制中心暴露到远程网络接口。

不打开浏览器的启动方式：

~~~bash
python sam_app.py ui --no-browser
~~~

## CLI 命令

SAM 还提供只读和 dry-run 导向的维护命令：

~~~bash
python sam_app.py verify
python sam_app.py audit
python sam_app.py doctor
python sam_app.py fleet-list
python sam_app.py fleet-audit
python sam_app.py fleet-dry-run
~~~

工作流 YAML 验证需要 PyYAML。只有在需要该可选操作时，才安装 CLI 诊断信息中指定的版本。

## 安全与范围

仓库清单检查和 dry-run 命令会报告状态及拟议操作，但不表示仓库已经被修改。审计通过也不能替代对证据、权限或 pull request 策略的审查。SAM 的本地 Web 服务仅允许通过 loopback 访问。

## 项目结构

- sam_app.py — 本地 Control Center 入口。
- tools/samctl.py — 命令行控制平面。
- .github/ — 仓库集合配置和工作流策略。
- docs/ — 架构与操作文档。

## 文档

- [Control Center 概览](CONTROL_CENTER.md)
- [架构](ARCHITECTURE.md)
- [快速入门](GETTING_STARTED.md)

## 参与和许可证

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
