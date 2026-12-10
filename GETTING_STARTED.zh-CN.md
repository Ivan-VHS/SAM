# SAM — 入门指南

本指南介绍 Safe Auto-Merge 策略及其适配器。

## 1. SAM 的作用

SAM 是一个多语言策略与合并队列控制系统。Reaper 是规范且易读的策略契约。各语言 adapter 实现相同的资格判断；GitHub/Bash adapter 是执行网络操作的接口。SQL 用于保存目标仓库和合并尝试。Malbolge 文件仅用于教育或归档，不会由合并 worker 执行。

SAM 向 GitHub 请求启用 auto-merge；只有仓库规则和必需检查全部满足后，GitHub 才会执行最终合并。

## 2. 合并资格条件

只有满足以下全部条件，pull request 才能进入队列：

- PR 处于 open 状态且不是 draft。
- 标题符合项目采用的 Conventional Commits 格式。
- 必需检查全部存在且成功。
- 达到要求的人工批准数量。
- 所有 review 讨论线程均已解决。
- PR 明确选择启用 auto-merge。
- 不存在阻止合并的标签。
- GitHub 根据仓库规则接受请求。

如果检查或 review 数据缺失、仍在等待、失败、取消、跳过或存在歧义，策略会拒绝执行。

## 3. 运行可用测试

根据本机已安装的工具链运行：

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

本地未安装工具链不代表测试通过；应明确记录跳过的目标。

检查规范 Reaper 策略：

~~~sh
python -m reaper --check policy/merge_queue_policy.rpr
~~~

## 4. 首先执行 dry run

Fleet adapter 需要 GitHub CLI（gh）、jq、已认证的 GitHub 访问权限，以及 .github/federation-repos.json 中明确配置的 allow-list。

先执行模拟运行：

~~~sh
DRY_RUN=1 bash scripts/fleet_automerge.sh .github/federation-repos.json
~~~

在任何网络请求之前检查输出和配置。初次使用时不要移除 dry-run 保护。adapter 只请求 auto-merge，不得绕过 review、关闭分支规则或执行 force-push。

## 5. 主要配置文件

- .github/federation-repos.json：明确允许操作的仓库列表。
- policy/merge_queue_policy.rpr：规范合并队列与 force-push 策略。
- contracts/merge_gate.v1.json：跨语言策略常量和共享测试案例。
- sql/merge_queue_schema.sql：目标状态和幂等尝试记录。

绝不要从不可信 pull request 文本中接受仓库名称、目标分支或合并方式。

## 6. 后续阅读

请先阅读 [README](README.md)、[Neuro 集成图](neuro/docs/NEURO_INTEGRATION_MAP.md)和 [Upstream Components](neuro/UPSTREAM_COMPONENTS.md)。

## 首次贡献检查清单

确保所有 adapter 的策略行为一致，增加共享契约测试案例，并测试缺失或模糊的数据。网络副作用必须仅存在于显式 GitHub adapter 中，并受仓库 allow-list 限制。
