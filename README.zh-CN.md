# SAM：本地生态系统控制中心

> 面向本地运行的控制中心与命令行工具，用于检查仓库工作流、执行交付策略并协调已配置的仓库集合。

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

请参阅 [CONTRIBUTING.md](CONTRIBUTING.md)、[SECURITY.md](SECURITY.md) 和 [LICENSE](LICENSE)。
