<div align="center">
<img src="docs/uiux/hero.svg" alt="SAM GitHub 交付控制中心视觉预览" width="100%" />

# SAM — GitHub 交付控制中心

**面向 Pull Request 证据、合并队列与受控自动合并的策略控制平面。**

[English](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

<img src="https://img.shields.io/badge/Workflow-PR%20delivery-171717?style=for-the-badge" alt="Pull Request 交付" />
<img src="https://img.shields.io/badge/Policy-fail--closed-f0c94a?style=for-the-badge" alt="Fail-closed 策略" />
<img src="https://img.shields.io/badge/Interface-CLI%20%2B%20Control%20Center-171717?style=for-the-badge" alt="CLI 与 Control Center" />
<img src="https://img.shields.io/badge/README-4_languages-f0c94a?style=for-the-badge" alt="四种语言" />
</div>

SAM 将本地 Control Center 与 CLI 统一到共享的策略、队列规划、审计和状态核对核心。它评估 Pull Request 是否具备必需证据，记录决策，并在操作后核对 GitHub 远端状态。目标是形成可审计、可预测的交付流程，而不是绕过仓库规则。

## 交付能力

- **Fail-closed 准入：**Pull Request 获准前必须具备最新审查与状态检查证据。
- **队列规划：**将符合条件的 Pull Request 组织为可审查的合并队列计划。
- **决策回执：**保存幂等决策及证据，供后续检查。
- **受控自动合并：**通过单一受控执行器请求 GitHub auto-merge。
- **远端状态核对：**区分请求被接受与 Pull Request 已实际合并。
- **共享策略核心：**本地 Control Center 与 CLI 使用相同决策路径。
- **仓库操作：**使用已记录的策略契约与生产力操作目录。

## 决策流程

获取 PR 状态 → 验证证据 → 评估策略 → 规划队列 → 请求获准操作 → 核对远端状态。

<img src="ui/sam-control-room-radar.svg" alt="SAM 控制室雷达视觉图" width="100%" />

## 快速开始

```sh
reaper reaper/application_core.rpr
reaper cmd/mq-orchestrator/console_shell.rpr
```

运行生态系统级审计：

```sh
make fleet-audit
make test-ecosystem-audit
```

## 安全与权限

SAM 不绕过分支保护、必需审查或状态检查。自动合并请求被接受不等于合并已完成；记录最终结果前必须核对远端 Pull Request 状态。

## 项目导航

- [架构](ARCHITECTURE.md)
- [合并门契约](contracts/merge_gate.v1.json)
- [Control Center](control-center/)
- [CLI 入口](sam.py)
- [133 项生产力操作](docs/SAM_PRODUCTIVITY_ACTIONS_133.md)
- [Capability Forge 目录](docs/CAPABILITY_FORGE_6448.md)

## 项目维护者

[ Ivan-VHS ](https://github.com/Ivan-VHS) · [贡献指南](CONTRIBUTING.md) · [许可证](LICENSE)
