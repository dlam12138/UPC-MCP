# 实现结构

```mermaid
flowchart LR
    AI[支持 MCP 的 AI 客户端] --> MCP[本地 stdio MCP · 25 工具]
    UI[本地设置页 / CLI] --> Cred[DPAPI 统一凭据]
    Cred --> CAS[CAS 协调器]
    MCP --> Public[匿名查询适配器]
    MCP --> Biz[独立业务服务]
    CAS --> Biz
    Public --> Balance[本人余额 / 空教室 / 公开指南 / 唐岛湾电量]
    Biz --> Systems[石光 / 课表 / 图书馆 / e站通]
```

## 代码

- `src/upc_mcp/server.py`：共享 MCP 入口、能力与状态。
- `src/upc_mcp/auto_auth/`：本地凭据、CAS 动态表单/票据、协调器、锁、退避和各系统 provider。
- `card_balance_*`、`classroom*`、`electricity*`、`shiguang*`、`library_*`、`timetable_*`、`service_portal_*`：平台适配器、服务及独立会话存储。
- `electricity.py`、`electricity_service.py`：唐岛湾剩余电量的匿名固定表单协议、精确房间归属校验和无状态服务；没有状态目录、凭据、缓存或默认房间。
- `settings_ui.py`、`settings_assets/`：短期 loopback 设置服务和离线前端资源。
- `cli.py`：本地设置、会话生命周期、MCP 配置生成及 stdio 启动。
- `tests/`：合成协议、隔离、并发、取消、代次与真实本地 stdio/HTTP 测试，不连接学校。

历史协议兼容模块与闭源占位适配保留签名与输入校验，在线校内接口默认返回 `interface_closed_source`。

## 2026-12-08 公开仓库接口闭源边界

接学校相关部门通知，因安全因素，本仓库中涉及校内系统（CAS 统一认证、校园卡余额、唐岛湾电费、空闲教室、图书馆座位、课表、石光及 e站通）的在线协议、内部端点、字段解析与签名逻辑已闭源停用；本机设置 UI、DPAPI 凭据与本地会话状态存储、25 个 MCP 工具注册及输入验证保留。

## 独立性

业务系统分别保存 Cookie/token、代次与锁。共同 CAS 锁只覆盖认证/取票/检查点，不覆盖业务建立或普通查询。慢图书馆请求不会持全局锁拖住课表；匿名查询不依赖共同凭据。

唐岛湾电量使用固定主机/路径的匿名 WebForms 表单，不读取统一账号或业务会话。一次查询只发一次 GET 和一次 POST：不跟随重定向、不使用环境代理、不自动重试、不保活、不轮询；GET/POST 各用独立 HTTP 客户端，避免 Cookie 或连接池跨查询留存。楼号/房间号只存在当前调用和返回中，不进入状态目录、缓存、日志或回执。学校端点当前是 HTTP；模块不提供关闭 TLS 校验或任意 URL/header/cookie 的入口。

每次读取至多一次明确认证恢复与一次只读重试。403、500、网络、解析或签名错误不一律触发登录。文件锁/DPAPI/同步网络工作移出事件循环；取消等待不提前释放仍被实际工作持有的锁。

写操作在提交前保存本地回执；超时或未知结果不自动重发。清除/换绑后，迟到结果与旧身份不能复活。安装、设置页面加载、工具发现和 CI 都不会提交真实报名/预约。

## 开发

在项目虚拟环境中安装开发依赖，运行：

```powershell
uv sync --locked --dev
uv run pytest tests -q
uv run ruff check src tests
uv build
```

Windows CI 运行相同回归。若修改线上契约，应以合法本人会话做少量必要只读验证，并把原始响应留在本地加密目录；提交到仓库的测试必须使用合成数据。
