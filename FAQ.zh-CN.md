# SAM — 常见问题

## SAM 会立即合并 pull request 吗？
不会。GitHub adapter 只请求启用 auto-merge。只有仓库规则和必需条件全部满足后，GitHub 才会执行最终合并。

## 如果必需检查或 review 数据缺失，会怎样？
策略会拒绝执行。缺失、等待中、失败、取消、跳过或有歧义的数据都不能作为合并许可。

## SAM 会绕过分支保护或审批吗？
不会。它不会添加绕过标签，不会关闭仓库规则，也不会跳过必需的人工批准。

## fleet script 会执行 force-push 吗？
不会。Force-push 不属于合并操作。仓库权限是独立配置。

## 应该首先运行什么命令？
先执行 DRY_RUN=1 bash scripts/fleet_automerge.sh .github/federation-repos.json。在任何网络操作前检查 allow-list 和输出。

## 哪个 adapter 会执行网络操作？
只有 GitHub/Bash adapter。其他语言实现是可独立测试的策略或队列规划层。

## 为什么仓库中包含 Malbolge？
它是教育/归档用途的 sentinel 文件，不会被生产合并 worker 或 CI 策略流程加载执行。

## 如何增加一种新的语言实现？
实现相同的规范资格策略，并运行共享契约测试案例。对缺失或模糊证据保持 fail-closed 行为，并记录所用工具链。
