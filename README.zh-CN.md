# SAM — SAFE AUTO-MERGE

<p align="center"><strong>策略优先的 GitHub 交付 / 受保护执行</strong></p>
<p align="center">[English (US)](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)</p>
<p align="center"><sub>SOVEREIGN EDITION 2027 · POLICY-FIRST DELIVERY CONTROL</sub></p>

## 1. 🜏 本体契约

SAM 是受保护的 GitHub 交付控制平面：评估 pull request 资格、规划合并队列、记录决策并协调远端合并状态，同时不取代 GitHub 的分支保护权威。

## 2. ⚔️ 主权宣言

策略引擎和队列逻辑可在本地检查，但真实执行依赖 GitHub API 和仓库权限。项目不是离线合并服务，也不会绕过评审、状态检查、分支保护或账户授权。

## 3. 🩸 血契规范

- 缺少或过期的必需评审/CI 证据时 fail closed。
- API 接受请求不等于合并完成。
- 对有副作用的 GitHub 操作使用幂等边界。
- 保留决策回执和状态协调证据。
- GitHub 分支保护始终具有最终权威。

## 4. 🔮 Ω 阶段路线图

当前：策略门、合并队列规划、单一受保护 GitHub actuator 和远端状态协调。下一阶段：更严格的决策回执、跨仓库策略可见性和队列观测。Ω：建立从策略评估到 GitHub 确认状态的可验证交付记录，不存在绕过通道或静默合并。

## 5. ⚙️ 自举链

SAM 消费 Reaper 策略/影响契约，并调用配置的 GitHub 集成。文档化审计使用 Make；不宣称自举编译器或无依赖独立二进制。

~~~sh
make fleet-audit
make test-ecosystem-audit
~~~

## 6. 🛡️ 威胁模型矩阵

| 威胁面 | 控制 / 响应 | 边界 |
|---|---|---|
| 评审或 CI 证据缺失/过期 | Fail closed；记录确切 blocker。 | 不得从缺失数据推断批准。 |
| 重复投递 / 重试 | 使用幂等键和动作回执。 | 未经主机确认，不假设 exactly-once。 |
| Auto-merge 请求已接受但仍待处理 | 从 GitHub 协调 pull request 状态。 | API 接受请求不等于合并完成。 |
| 权限或分支规则绕过 | 采用最小权限；保持 GitHub 保护规则启用。 | SAM 不绕过必需审批或检查。 |

## 7. 📐 一致性向量

运行 fleet audit 和 ecosystem tests，再检查对应 commit 的 CI。启用写入前，应使用 fixture 测试 allow/deny 与状态协调。

~~~sh
make fleet-audit
make test-ecosystem-audit
~~~

这些命令定义验证路径，并非通用通过率承诺。请针对精确 commit 查看 CI。

## 8. 🗣️ 错误方言

保留策略决策、PR 编号/修订、base/head、检查与评审证据、GitHub API 响应和 reconciliation 结果。仅使用实现实际定义的稳定代码。

保留策略结果、PR 修订版本、检查/评审证据、GitHub 响应和状态协调结果。区分 blocked、pending、rejected 与 merged。

## 9. 🧬 ABI / 类型代数

`contracts/merge_gate.v1.json` 定义 merge-gate 契约。Reaper 负责可读策略和变更影响；SAM 负责受保护执行、队列和状态协调。GitHub 对分支规则和最终合并状态保持权威。

## 10. ⏳ 时间锚点

- Anchor date: **2026-12-28**
- Baseline commit: `292b83dc0822d9a6777327855a698127624fe8cb6303e8b40b0a4eb1e4cb3fff`
- Git tree object: `6cc48bb08b37a43d0c6adcbf677a809ad1e4f79ffe9ae06c68827036ead186cc`

Commit 和 Git tree ID 标识精确基线快照，是原生 Git 对象 ID，不是虚构 SHA-3 摘要，也不代表已签名发行版。

## 11. 🎭 美学原型

Dark Architect / Command Rail：黑石墨控制表面、严谨状态字体、克制信号色、证据优先表格，并清楚区分 planned/requested/pending/blocked/merged。

## 12. 🔄 生态共生

Reaper 提供策略和影响分析；SAM 将授权决策转化为 GitHub 请求。生态契约不会转移仓库所有权，也不会覆盖 GitHub 保护规则。

## 13. 🪦 反模式墓园

不绕过直接合并。不伪造审批。不把 HTTP 成功当作合并完成。源码中不放凭据。没有幂等性不重试。不声称所有目录动作对每个仓库都启用。

## 14. 📜 许可证即契约

Apache License 2.0。保留 LICENSE、NOTICE 和第三方声明。本 README 不在实际许可证之外增加限制。

## 15. ✍️ 作者签名

仓库所有者 / 维护者标识：`Ivan-VHS`。本文不声明个人 GPG 指纹；请通过 GitHub 元数据核验签名。

**Maintainer seal:** Ivan-VHS · SAM · Sovereign Edition 2027

---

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
