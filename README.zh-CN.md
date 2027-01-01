<!-- SAM README · 简体中文 · top-tier repository identity v1 -->
<div align="center">
<img src="docs/uiux/hero.svg" alt="SAM GitHub delivery control center visual preview" width="100%" />
<img src="src/ui/sam-control-room-radar.svg" alt="SAM control-room radar visualization" width="100%" />

# SAM — GitHub 交付控制中心

**以策略为先的控制平面，用于 Pull Request 证据、合并队列与受控自动合并。**

[English](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

<img src="https://img.shields.io/badge/Workflow-PR%20delivery-171717?style=for-the-badge" alt="Pull request delivery" />
<img src="https://img.shields.io/badge/Policy-Fail--closed-d4af37?style=for-the-badge" alt="Fail-closed policy" />
<img src="https://img.shields.io/badge/Interface-CLI%20%2B%20Control%20Center-171717?style=for-the-badge" alt="CLI and Control Center" />
</div>

## 项目概览

SAM 将本地 Control Center 与 CLI 建立在统一的策略、队列规划、审计和状态对账核心之上。它评估 Pull Request 是否具备所需证据，记录决策，并在操作后核对 GitHub 远端状态。目标是实现可预测且可审计的交付，而不是绕过仓库规则。

## 交付能力

- 失败即关闭的资格判定：Pull Request 获准前必须具备最新评审和状态检查证据。
- 队列规划：将符合条件的 Pull Request 编排为可审查的合并队列计划。
- 决策回执：保存幂等决策及其证据，供后续检查。
- 受控自动合并：通过单一受控执行器请求 GitHub auto-merge。
- 远端状态对账：区分请求已受理与 Pull Request 实际完成合并。
- 共享策略核心：本地 Control Center 与 CLI 使用同一决策路径。
- 仓库操作遵循已文档化的策略契约和效率动作目录。

## 决策与对账流程

```text
收集 Pull Request 状态 → 验证必要证据 → 评估策略 → 规划队列 → 请求获准操作 → 对账远端状态。
```

## 快速开始

```bash
reaper reaper/application_core.rpr
reaper cmd/mq-orchestrator/console_shell.rpr
make fleet-audit
make test-ecosystem-audit
```

## 安全与权限

SAM 不绕过分支保护、必需评审或状态检查。自动合并请求被接受不代表已经完成合并；记录最终结果前必须核对远端 Pull Request 状态。

## 架构职责

Reaper 判断操作是否符合策略，并记录策略证据。宿主适配器执行 GitHub 远端操作，并须在报告完成之前核对实际远端状态。

## 文档

- [Architecture](docs/ARCHITECTURE.md)
- [Merge-gate contract](config/contracts/merge_gate.v1.json)
- [Control Center](docs/control-center/)
- [Reaper application core](src/reaper/application_core.rpr)
- [Reaper command shell](src/cmd/mq-orchestrator/console_shell.rpr)
- [133 productivity actions](docs/SAM_PRODUCTIVITY_ACTIONS_133.md)
- [Capability Forge catalogue](docs/CAPABILITY_FORGE_6448.md)
- [Contributing](docs/CONTRIBUTING.md)
- [License](LICENSE)

## 审计与验证

Run the audit and ecosystem verification targets shown above. Remote completion must always be based on a reconciled GitHub state, not only on an accepted API request.

## 参与贡献与许可

Contributions should follow [CONTRIBUTING.md](docs/CONTRIBUTING.md). Licensing terms are in [LICENSE](LICENSE).

---

<sub>Maintained by [Ivan-VHS](https://github.com/Ivan-VHS). Repository protection and required evidence remain authoritative.</sub>
