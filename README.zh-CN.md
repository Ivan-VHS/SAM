# SAM — Safe Auto-Merge

<p align="center"><strong>以策略为先的 GitHub pull request 安全自动合并控制平面。</strong></p>
<p align="center">[English (US)](README.md) · [Українська](README.uk.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md)</p>

<p align="center"><img src="docs/uiux/hero.svg" alt="SAM visual identity and control-plane preview" width="100%"></p>
<p align="center"><sub>概念预览，并非实时操作仪表盘。</sub></p>

[Project Atlas](https://cdn.jsdelivr.net/gh/Ivan-VHS/SAM@main/PROJECT_ATLAS.html) · [Manifest](project-atlas/atlas.json) · [Atlas builder](tools/project_atlas.py)

## 项目概览

SAM 评估 pull request 的合并资格、规划合并队列、记录幂等决策，并协调 GitHub 侧的合并状态。它是一个受控自动化层：策略评估是显式的，被拒绝的状态转换可审计，而仓库保护规则仍由 GitHub 执行。Reaper 继续作为可读合并策略的规范所有者；SAM 提供运行控制平面和受保护的执行器路径。

## 核心能力

- 对必需评审和状态检查执行 fail-closed 资格评估。
- 具备冲突意识的合并队列规划和可审计决策回执。
- 协调 GitHub 侧的 auto-merge 与 pull request 状态。
- 一个采用最小权限的生产级 GitHub actuator。
- 133 项 Reaper 生产力动作，覆盖仓库、PR、策略、CI、评审、队列、审计和交付流程。
- Reaper Capability Forge 提供跨 64 个运营域的 6,448 个可寻址动作、受限分页和唯一受保护的自动合并请求路径。

## 决策生命周期

Pull request 进入流程时带有 base/head 身份及可用的评审和 CI 证据。SAM 评估所有已配置要求，记录候选项可合并或被阻止的原因，并且只将符合条件的工作放入队列。发送自动合并请求前，actuator 会检查授权边界，再通过配置的 GitHub 集成提交请求。之后 reconciliation 读取主机状态；只有 GitHub 确认最终状态，才会报告合并完成。

1. 确定确切的 pull request 修订版本和目标分支。
2. 加载必需的评审与 CI 证据；拒绝缺失或过期的证据。
3. 评估带版本的策略并保存可审计决策。
4. 提交一个已授权且幂等的 GitHub 自动合并请求。
5. 协调远程状态，并且只报告 GitHub 确认的结果。

合并队列必须可观察且可解释。对于每个候选项，操作人员都应能够查看被评估的修订版本、未满足的要求、阻塞原因、队列位置、授权结果、GitHub 请求状态以及最终主机状态。这些记录可帮助维护者区分被阻止的 pull request、失败的 API 请求，以及 GitHub 已接受但尚未完成的请求。

## 架构与信任边界

SAM 将策略输入、资格评估、队列规划、动作授权、GitHub 请求和结果协调分离。合并门采用 fail-closed 原则：缺少证据或证据不明确时，不会自动获得批准。Reaper 拥有人类可读的策略和变更影响分析；SAM 将获准的决策转换为范围受限的 GitHub 操作。分支保护、评审要求、状态检查和最终合并状态仍以 GitHub 为准。

## 审计与状态协调

每项决策都应关联到确切的 pull request 修订版本、目标分支、必需检查、评审状态和策略版本。权限缺失、API 数据不可用、状态过期或证据冲突都应成为阻断条件，而不是被推断为批准。保留幂等键和动作回执，确保重试不会重复副作用。每次请求后都应检查 GitHub 中的最终 PR 状态；仅仅 API 接受请求并不能证明合并成功。

使用权限仅限于 actuator 所需范围的专用 GitHub installation。在启用写入操作前，先用 fixture 和负向案例测试策略决策。dry-run 或 mock 测试无法证明生产令牌、installation 或仓库规则配置正确。

## 快速检查

~~~sh
make fleet-audit
make test-ecosystem-audit
~~~

## 安全与限制

SAM 向 GitHub 请求 auto-merge；它不会立即合并 pull request，也不会绕过分支保护、审批或必需检查。GitHub 负责执行仓库规则，并可能让请求保持待处理状态，直到所有条件满足。队列规划并不能保证未来不会发生合并冲突。动作数量表示可寻址能力，并不意味着每个仓库或账户都启用了所有动作。

不要将生产凭据写入测试 fixture 或文档。使用最小权限的 GitHub installation，并将仓库设置与应用策略分开审查。

## 工程质量

测试应覆盖符合与不符合条件的 pull request、缺失评审、失败或过期的检查、过期 head commit、权限拒绝、API 超时、重复投递，以及待处理请求后的状态协调。决策回执应能够检查每次允许或拒绝的原因。

## 参与贡献

合并策略变更必须同步更新 Reaper 规范契约和 SAM 对应的验证测试。GitHub actuator 改动必须保留最小权限、明确授权、幂等性和结果协调。为缺失评审、检查失败、修订过期、权限错误和重复请求添加负向测试。切勿将凭据提交到源代码管理。PR 应说明测试使用了 fixture、模拟 API 还是真实 GitHub 仓库。

## 文档

[133 项 Reaper 生产力动作](docs/SAM_PRODUCTIVITY_ACTIONS_133.md) · [Capability Forge 6,448](docs/CAPABILITY_FORGE_6448.md) · [架构](ARCHITECTURE.md) · [合并门契约](contracts/merge_gate.v1.json) · [Reaper 变更影响集成](reaper-ops/change_impact.rpr) · [文档](docs/) · [发行版本](https://github.com/Ivan-VHS/SAM/releases) · [许可证](LICENSE) · [许可与协作](LICENSING_AND_COLLABORATION.md)

---

<p align="center"><sub>SAM · Safe Auto-Merge · Policy-first delivery automation · Four languages</sub></p>
