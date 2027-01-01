# SAM — GitHub 交付控制中心

> 基于策略的控制平面，用于审查 Pull Request 准入条件、规划合并队列、请求受控的 auto-merge，并核对最终结果。

[English (US)](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · **简体中文**

<p align="center"><img src="docs/uiux/hero.svg" alt="SAM GitHub delivery control center visual preview" width="100%"></p>
<p align="center"><sub>Visual identity preview — not a live operational dashboard.</sub></p>

SAM 将本地 Control Center 与 CLI 建立在同一套策略、队列规划、审计和状态协调核心之上。它评估 Pull Request 是否具备所需证据，记录决策，并在操作后核对 GitHub 远端状态。目标是让交付过程可预测、可审计，而不是绕过仓库规则。

## 交付能力

- **Fail-closed 准入：** 请求合并前必须具备最新的 review 和状态检查证据。
- **队列规划：** 将符合条件的 Pull Request 组织为可审阅的合并队列计划。
- **决策凭证：** 保存幂等决策及其证据，便于后续检查。
- **受控 GitHub 操作：** 通过单一受控 actuator 请求 GitHub auto-merge。
- **远端状态协调：** 区分请求已被接受与 Pull Request 已真正合并。
- **共享策略核心：** 本地 Control Center 和 CLI 使用相同的决策路径。
- **Reaper 集成：** 使用已文档化的策略契约和效率操作目录。

已发布的 Reaper 效率操作目录记录了 133 项交付与仓库操作。Capability Forge 规范描述了覆盖 64 个操作域的 6,448 个可寻址操作；这些数字说明文档化的接口范围，并不表示所有环境都启用了每一项操作。

## 快速开始

启动本地 Control Center：

```sh
python sam.py
```

查看 CLI 选项：

```sh
python sam.py --help
```

运行仓库审计目标：

```sh
make fleet-audit
make test-ecosystem-audit
```

请求远程操作前，请配置 GitHub 集成及相应权限。

## 安全与权限边界

SAM 不会绕过 branch protection、必需的 review 或必需的状态检查。它只向 GitHub 请求 auto-merge；仓库规则的执行以及满足条件后的最终合并仍由 GitHub 负责。

API 请求成功并不代表合并已经完成。SAM 分别记录请求、决策和经核对的远端状态。证据缺失、过期或不明确时必须拒绝操作。任何具有副作用的操作都应保持幂等并留下审计记录。

## 文档与实现

- [系统架构](ARCHITECTURE.md)
- [Merge gate 契约](contracts/merge_gate.v1.json)
- [133 项效率操作](docs/SAM_PRODUCTIVITY_ACTIONS_133.md)
- [Capability Forge 目录](docs/CAPABILITY_FORGE_6448.md)
- [文档目录](docs/)
- [发布版本](https://github.com/Ivan-VHS/SAM/releases)
- [贡献指南](CONTRIBUTING.md) · [许可证](LICENSE)

## 搜索关键词

GitHub auto-merge 自动化 · Pull Request 策略门禁 · 合并队列规划 · CI 状态检查 · review 准入 · GitHub 交付控制平面 · 审计凭证 · 仓库自动化
