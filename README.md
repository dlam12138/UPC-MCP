<div align="center">

<img src="docs/assets/cover.svg" alt="UPC-MCP — 校园服务，问一句就好" width="100%">

<p><strong>中国石油大学（华东）校园服务 · 非官方项目 · 本地运行 · MCP</strong></p>

> [!IMPORTANT]
> ## 关于 UPCPocket 开源项目参赛、AGPL-3.0 协议合规及部分接口闭源的声明
>
> 我们注意到最近金山杯校园AI大赛正在举办，与此同时，我们在此严肃声明：
>
> 开源项目 UPCPocket（GitHub 仓库：[https://github.com/dlam12138/UPCPocket](https://github.com/dlam12138/UPCPocket)）的原开发团队已报名参加本次比赛，参赛方向涵盖 14（食堂个人饮食管理）、16（古镇口卓越楼智能导航）、17（校园百事通统一查询服务）等赛道。
>
> 近期我们注意到部分参赛队伍计划基于 UPCPocket 进行修改后提交参赛。本项目采用 **AGPL-3.0（GNU Affero General Public License v3.0）** 开源协议，为保障开源生态、校园数据安全及比赛公平性，现作如下声明：
>
> 1. **必须保留版权与署名**：任何基于 UPCPocket 修改或衍生的作品，必须在代码仓库、软件界面及参赛申报材料中明确标注原作者及原项目链接，严禁抹除原版权声明或将原项目核心功能申报为自研成果。
> 2. **强制同协议开源**：AGPL-3.0 具有强传染性，所有二次开发后的衍生项目必须同样以 AGPL-3.0 协议公开全部源代码；即使仅通过网页、小程序或服务器端提供远程访问，同样触发完整开源义务。
> 3. **禁止违规闭源参赛**：未履行上述署名及开源义务即直接提交参赛的行为，构成对 AGPL-3.0 协议的违约与侵权。
> 4. **部分接口闭源说明**：接学校相关部门通知，因安全因素，原团队将对本项目中的部分接口进行闭源处理。请各相关开发者与参赛队伍注意接口及代码变更，遵守校园网络安全规定，切勿违规抓取、调用或传播未经授权的校内接口。
>
> 我们欢迎大家在遵守开源协议与校园安全规范的前提下进行技术交流。对于违反协议或存在抄袭、套壳行为的参赛作品，原团队将保留提交 Git 历史记录向比赛组委会申诉及追究相关责任的权利。
>
> **UPCPocket 开发团队**  
> **2026年12月8日**

[![Release](https://img.shields.io/github/v/release/dlam12138/UPC-MCP?color=355e45&label=release)](https://github.com/dlam12138/UPC-MCP/releases)
[![Windows CI](https://github.com/dlam12138/UPC-MCP/actions/workflows/ci.yml/badge.svg)](https://github.com/dlam12138/UPC-MCP/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12%2B-355e45)
![Tools](https://img.shields.io/badge/MCP_tools-25-708b46)
[![License](https://img.shields.io/badge/license-AGPL--3.0--only-708b46)](LICENSE)

[开始使用](#开始使用) · [让 Agent 配置](#让-agent-配置) · [功能范围](docs/FEATURES.md) · [完整配置指南](docs/CONFIGURATION.md) · [下载 Release](https://github.com/dlam12138/UPC-MCP/releases)

</div>

UPC-MCP 是面向支持 MCP 的 AI 客户端的本地服务。当前公开源码保留本机设置、加密存储、CLI 与 25 个工具的契约和输入校验；校内在线查询、报名和预约适配器已停用，调用时明确返回闭源状态。

这是**个人开发的非官方项目，与中国石油大学（华东）及相关系统运营方无隶属关系，未经其官方认可或背书**，仅面向本人账号使用。账号密码在本机设置页填写，加密保存；无需把密码发给 Agent，也不需要写进 MCP 配置。

> **2026-12-08 公开仓库接口闭源边界**：本仓库当前保留本机设置页（DPAPI 凭据与本地会话状态管理）、CLI 命令及全部 25 个 MCP 工具协议骨架与输入校验；涉及校内系统的 CAS 统一认证、校园卡余额、唐岛湾电费、空闲教室、图书馆座位、课表、石光及 e站通在线适配器、签名逻辑与内部端点已按安全因素闭源停用，并在调用校内适配器时显式返回 `interface_closed_source`。历史 Release 工件与标签仍按其原提交及原许可保留，不回溯修改。

<p align="center"><img src="docs/assets/settings.png" alt="使用合成状态展示的 UPC-MCP 本地账号与连接设置页" width="100%"></p>

## 现在能做什么

当前公开源码可启动本机设置页、管理 DPAPI 加密凭据和本地会话记录、输出客户端 MCP 配置，并注册原有 25 个工具。保存账号或发现工具不代表学校认证或在线业务可用；校内适配器返回 `interface_closed_source`，不会发起学校请求。

### 历史 v1.3 Release 的能力

以下表格记录既有 v1.3 工件的能力，不代表当前公开源码仍能在线使用。历史工件和标签保留原字节及当时许可，其学校服务可用性也不作保证。

| 服务 | 能力 | 工具数 |
| --- | --- | ---: |
| 校园卡 | 本人余额、未结算金额 | 1 |
| 唐岛湾电量 | 学校实时楼号目录；本次明确楼号 + 房间号的剩余电量（度/kWh），不保存目标 | 2 |
| 空闲教室 | 唐岛湾 / 古镇口，按日期和节次；全部范围先给目录概览，1–2 栋逐间 detail 判定占用 | 1 |
| 石光第二课堂 | 活动搜索与详情、参与记录、学分学时、成绩单、报名 | 6 |
| 图书馆 | 馆区、房间、座位、时段、本人预约、预约提交 | 6 |
| 校园 App 课表 | 学期列表、指定教学周课表、最多 14 天自然日期范围 | 3 |
| e站通 | 登录后完整可见目录检索（未登录显式退回公开目录）、办事指南、本人待处理、在办申请状态与可用进度 | 4 |
| 通用 | 能力、本地会话状态与设置入口信息 | 2 |

**历史 v1.3 的 25 个工具中，23 个只读，2 个提交操作。** 当时的报名与预约仅在用户明确选择目标并要求提交时调用，结果未知时不自动重发；当前源码中的这两项也已停用。[查看工具契约与覆盖边界 →](docs/FEATURES.md)

**v1.3 历史更新：** 新增唐岛湾剩余电量查询，教室占用改由单教室详情独立判断；保留余额账号绑定、课表日期范围查询及 e站通完整账号目录检索。旧版用户的状态目录迁移见[升级指南](docs/CONFIGURATION.md#从-010-或-12-升级到-13)。

## 开始使用

以下下载、配置账号和 Agent 安装步骤针对**历史 v1.3 Release**。从当前 `main` 安装时，只能使用上述公开骨架与本机管理功能，账号检查和校内工具会返回闭源状态；不要将这些步骤视为当前源码的在线验收说明。

**需要：Windows 10/11、Python 3.12+、支持 stdio MCP 的 AI 客户端。** 当前版本不捆绑 Python，账号存储使用 Windows DPAPI。

### 1. 下载并安装

在 [Releases](https://github.com/dlam12138/UPC-MCP/releases/latest) 下载 `UPC-MCP-v1.3-source.zip`，解压到自己的目录，例如 `E:/CampusMCP`，双击 **安装.cmd**。

安装器会在项目内创建 `.venv`、安装依赖并打开设置页，不替换全局 Python。也可以用 Git：

```powershell
git clone --branch v1.3 --depth 1 https://github.com/dlam12138/UPC-MCP.git E:/CampusMCP
powershell -NoProfile -ExecutionPolicy Bypass -File E:/CampusMCP/scripts/setup.ps1
```

安装时需要联网下载依赖。习惯直接安装 wheel 的用户，可下载 `upc_mcp-1.3-py3-none-any.whl`；步骤见[配置指南](docs/CONFIGURATION.md#方式三安装-wheel)。

### 2. 在本机配置账号

在打开的页面填写学校账号、密码和确认密码，点击“保存账号”。按需检查石光、课表、图书馆和 e站通的连接。

- 石光、课表、图书馆和 e站通共用 CAS 凭据，各自保存业务会话；缺会话或明确失效时自动恢复。
- 空闲教室无需登录；e站通未配置账号时只返回公开目录/公开指南，并在结果中明确标注范围，不能代表本人完整可见内容。
- 空闲教室结果仅来自校内目录与逐间校验契约（当前版本校内在线接口已闭源停用），`only_available` 仅用于区分普通自习室与名称受限教室。
- 校园卡余额、唐岛湾电量与各需认证系统的校内在线适配器当前均已闭源停用（返回 `interface_closed_source`）；本地账号设置与 DPAPI 会话状态管理仍保留在本机。

以后双击 **打开本地设置.cmd** 即可管理账号。页面显示“已保存会话”只代表本地有记录；历史 v1.3 中点击“检查连接”才尝试在线核验，当前源码的检查入口返回闭源状态。

### 3. 加到 AI 客户端

复制设置页下方的 **MCP 配置**，合并到客户端的 MCP 设置中，保留已有其他服务，然后重新连接。

也可以让程序输出本机真实配置：

```powershell
& E:/CampusMCP/.venv/Scripts/upc-mcp.exe mcp-config
```

配置里只有可执行文件和启动参数，**不需要学校密码**。安装目录和状态目录由本机生成，不要直接复制别人的绝对路径。[客户端配置、指定数据目录与排查 →](docs/CONFIGURATION.md)

## 让 Agent 配置

下面的提示词明确安装**历史 v1.3 Release**。把它交给有本机终端能力的 Agent，由它安装和接入，你在本机页面填写密码；它不用于安装当前 `main`：

```text
请从 https://github.com/dlam12138/UPC-MCP/releases/tag/v1.3 下载固定 v1.3，
核对同一 Release 的 SHA256SUMS，安装到我指定的目录。
先读 README.md、docs/CONFIGURATION.md 和 docs/AGENT_SETUP.md。
用 scripts/setup.ps1 -NoBrowser 安装到项目虚拟环境，
再用 upc-mcp mcp-config 生成真实配置，并合并到我当前客户端的 MCP 配置。
保留其他 MCP 服务，设置页和 MCP 使用同一状态目录。
启动 upc-mcp settings，让我在本机页面自行填写账号密码；不要让我把密码发到聊天。
接入后检查 list_tools（v1.3 预期 25 项）和 upc_capabilities。
记录包版本、Release tag 和资产 SHA256，方便复现 bug；不要上传个人业务数据。
不要在安装测试中提交报名、预约、申请或签到。
如果你没有修改客户端配置的权限，请给出准确配置和操作入口，不要声称已完成接入。
```

[完整 Agent 配置指引与验证标准 →](docs/AGENT_SETUP.md)

## 凭据与数据怎么处理

- **密码留在本机**：隐藏输入 / 本地页面，DPAPI CurrentUser 加密；当前源码的 CAS 适配器已停用，不向学校发送密码。历史 v1.3 曾通过验证 TLS 的官方 CAS HTTPS 完成认证。
- **业务会话分开**：四个需登录平台独立 Cookie/token、锁和代次，清除或换绑会拒绝迟到结果；匿名工具不依赖共同认证。
- **电量查询不落盘**：楼号/房间号只用于当前 MCP 调用和必要的结果回显，不写入设置、状态目录、日志、遥测、缓存、回执或测试 fixture；没有默认宿舍、历史或“上次查询”。MCP 客户端和宿主聊天仍可能按自己的策略记录工具参数。
- **设置页仅本机开放**：随机 loopback 端口、短期启动授权、同源校验和本地资源；没有 CDN 或分析脚本。
- **发布内容已筛选**：不包含任何人的凭据、个人业务原文、浏览器 profile、研究抓包或本地运行状态；界面图使用合成状态。
- **工具结果会进入 AI 客户端**：当前源码返回本机管理信息与闭源状态。历史 v1.3 的课程、活动、成绩、申请、电量等查询结果会交给所选客户端与模型服务处理。

[隐私与发布审计说明 →](docs/PRIVACY.md)

## 当前版本的明确边界

- 当前公开源码不提供校内在线查询或提交，保存凭据、读取本地会话记录与工具注册成功均不代表学校登录或业务成功。
- 历史 v1.3 与当前源码使用相同工具名称，判断行为时须同时确认安装的版本与来源提交。

### 历史 v1.3 的业务限制与验证范围

以下只记录历史工件的限制及当时验证，不是当前闭源骨架的业务验收结论。

- 学校可能要求验证码或二次验证；不承诺永久免交互。
- 课表按周查询；支持最多 14 天的自然日期范围工具，没有整学期工具；e站通待办/在办申请按页返回，`total`、`has_more`、`complete_for_page`、`complete_for_scope` 明确区分单页与全部范围，不声称未读取的页已查完。
- 学校未提供的学分要求、流程节点或进度保持未知。
- 电量只支持唐岛湾公开表单，不提供古镇口、充值、欠费金额或电表更新时间。楼号与房间号必须由本次请求同时给出；缺任一项不调用，也不从账号、旧聊天、历史或默认宿舍推断。剩余电量单位是度（kWh），不是人民币余额。已按用户指定目标验证两次真实读数及一次模糊匹配拒绝；不保存真实楼房号或读数。
- 报名、预约提交已有代码与合成测试，**未通过真实提交作为发布验收**；安装和 CI 不会替用户提交。
- 不提供校园卡流水、电费充值/欠费、签到/补签、取消报名、自动抢座或 e站通代提交。

## 开发与文档

```powershell
uv sync --locked --dev
uv run pytest tests -q
uv run ruff check src tests
uv build
```

源码不需要 Node.js；设置页的 HTML、CSS、JavaScript 和字体已随包提供。

| 文档 | 内容 |
| --- | --- |
| [配置指南](docs/CONFIGURATION.md) | 安装、账号、MCP 接入、状态目录和排查 |
| [Agent 配置](docs/AGENT_SETUP.md) | 可复制提示词、自动安装边界和验收 |
| [功能范围](docs/FEATURES.md) | 25 工具与实际覆盖 |
| [架构](docs/ARCHITECTURE.md) | 模块、认证、会话与故障隔离 |
| [隐私](docs/PRIVACY.md) | 凭据、AI 查询数据和发布内容 |
| [更新日志](CHANGELOG.md) | 版本变更、升级迁移与已知限制 |
| [第三方声明](THIRD_PARTY_NOTICES.md) | 协议参考、字体和依赖 |

## 版权与开源协议（AGPL-3.0-only）

Copyright © UPCPocket 开发团队。原项目仓库：[dlam12138/UPCPocket](https://github.com/dlam12138/UPCPocket) · [dlam12138/UPC-MCP](https://github.com/dlam12138/UPC-MCP)。

当前源码及其开发包采用 GNU Affero General Public License v3.0 only（[AGPL-3.0-only](LICENSE)）。任何基于本项目或 UPCPocket 的修改、衍生作品（包括通过网页、小程序或服务器端远程提供交互访问的服务），均须保留原作者版权署名与原项目链接，并以 AGPL-3.0 协议公开全部源代码。原 v1.3 Release 工件适用[固定 v1.3 标签的 MIT 许可](https://github.com/dlam12138/UPC-MCP/blob/v1.3/LICENSE)。界面字体按 SIL Open Font License 分发，详见第三方声明。
