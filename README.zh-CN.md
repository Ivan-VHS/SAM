# SAM：本地生态系统控制中心

![SAM — Ivan-VHS portfolio hero](docs/uiux/hero.svg)

**IVAN-VHS / IMPERIAL NOIR & GLASS.** 本项目采用统一的作品集视觉外壳，同时保留 SAM 明确的合并策略、审批门槛和仓库安全边界。[作品集品牌规范](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_PORTFOLIO_BRAND_STANDARD_V1.md)。

![SAM — Ivan-VHS portfolio hero](docs/uiux/hero.svg)

**IVAN-VHS / IMPERIAL NOIR & GLASS.** 作品集采用统一的视觉外壳；每个产品自身的用途、技术边界、成熟度与身份仍是首要准则。

![SAM — Ivan-VHS portfolio hero](docs/uiux/hero.svg)

**IVAN-VHS / IMPERIAL NOIR & GLASS.** 本项目采用统一的作品集视觉外壳，同时保留 SAM 明确的合并策略、审批门槛和仓库安全边界。[作品集品牌规范](https://github.com/Ivan-VHS/Reaper/blob/main/docs/IVAN_VHS_PORTFOLIO_BRAND_STANDARD_V1.md)。

**多语言策略与合并队列控制系统。**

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

<p align="center"><sub>Fail closed. Act once. Reconcile before claiming success.</sub></p>


## 6. 🧩 语言与集成工具链

SAM 使用 **Reaper** 作为规范化、可读的策略语言，并通过固定版本的上游参考运行时执行一致性测试；同时提供 **SAM Integration Language (SIL) v1**，用于声明式集成清单。SIL 编译为规范 JSON，不执行 shell 命令，也不保存凭据。

```sh
python tools/samctl.py language info
python tools/samctl.py language install
python tools/samctl.py language verify
python tools/samctl.py integration validate
python tools/samctl.py integration compile
```

管理命令可验证注册表、列出 SAM 自有的检查/CLI 条目、预览退役操作，并且只清理明确允许的生成文件目录。退役只更新本地注册表和审计记录，不删除 GitHub workflow、分支保护或真实 required checks。清理默认采用 dry-run。

详见：[语言与管理契约](docs/SAM_LANGUAGES_AND_ADMIN_V1.md)、[SIL v1](docs/SIL_V1.md)、[管理 v1](docs/SAM_ADMINISTRATION_V1.md)。
