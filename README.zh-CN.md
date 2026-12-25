# SAM — Safe Auto-Merge

<p align="center"><strong>以策略为核心的 GitHub Pull Request 安全自动合并控制平面。</strong></p>
<p align="center">[English](README.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md) · [Українська](README.uk.md)</p>

<p align="center"><img src="docs/uiux/hero.svg" alt="SAM 品牌视觉与控制平面预览" width="100%"></p>
<p align="center"><sub>视觉概念预览，并非实时运行的仪表板。</sub></p>

## 项目简介

SAM 评估 Pull Request 的合并资格、规划合并队列、记录具备幂等性的决策，并同步 GitHub 端的执行结果。Reaper 仍是可读合并策略的规范所有者。

## 主要功能

- 对评审和必需状态检查执行失败即关闭的资格判断。
- 合并队列规划与可审计的决策记录。
- 同步和核对 GitHub 侧的合并状态。
- 采用最小权限的单一生产 GitHub 执行器。

## 快速检查

~~~sh
make fleet-audit
make test-ecosystem-audit
~~~

## 安全边界

SAM 只请求 GitHub 自动合并，不会立即合并 Pull Request，也不会绕过分支保护、审批或必需检查。仓库规则仍由 GitHub 强制执行。

**了解更多：**[架构](ARCHITECTURE.md) · [合并门禁契约](contracts/merge_gate.v1.json) · [文档](docs/) · [发布版本](https://github.com/Ivan-VHS/SAM/releases) · [许可证](LICENSE)
