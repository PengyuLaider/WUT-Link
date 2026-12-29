<p align="center">
  <a href="../README.md"><img src="images/wut-link.svg" width="46" height="46" alt="WUT Link"></a><br>
  <a href="../README.md"><b>WUT Link</b></a>　|　<a href="README.md">手册</a> · <a href="download.md">下载</a> · <a href="../Desktop/README.md">Windows</a> · <a href="../portable/README.md">Mac 与 Linux</a> · <a href="remote.md">远程工位</a> · <b>排查</b> · <a href="privacy.md">隐私</a> · <a href="development.md">开发</a> · <a href="../CHANGELOG.md">更新</a>
</p>

# 故障排查

按当前看到的状态选择问题。远程主机只有一条管理路径时，先保留这条连接。

| 当前现象 | 从哪一步开始 |
| --- | --- |
| 安装包打不开、系统告警 | [检查版本与校验值](#install) |
| 未检测到 Wi-Fi，或无法切换 | [查看网卡与权限](#wifi) |
| Wi-Fi 已连接，显示等待认证 | [查看门户和设备名额](#login) |
| 显示外网，也显示工作网络 | [看懂网络标签](#scope) |
| 可以上网，却连不回工位 | [检查远程路径](#remote) |
| 关掉 UU 后又自己启动 | [调整进程恢复策略](#uu) |
| 速度空白或关闭窗口后还在运行 | [查看采样与后台状态](#monitor) |

<a id="install"></a>
## 安装与更新

**安全软件提示风险。** 请先暂停安装，保留检测名称、文件名和文件 SHA-256，核对[对应版本](download.md#verify)的发行包。Windows 安装包未做发布者代码签名，Mac 包未公证。文件摘要相同只说明内容与发布文件一致。不要关闭安全防护或设置目录排除来运行文件。

**安装向导找不到文件。** 完整解压 ZIP。不要只复制 `WUT-Link-Setup.exe`。请让它和同一版本的 MSI 保持在同一个目录。

**更新后看不到界面。** 登录启动项只启动后台监控。请从 Windows 开始菜单打开“WUT Link 校园网助手”。Mac 打开“应用程序”里的 WUT Link。Linux 安装 DEB 后运行 `wut-link`，确认装有 `python3-tk`、`python3-pil` 与 `python3-pil.imagetk`，需要中文字体时安装 `fonts-noto-cjk`。

<a id="wifi"></a>
## 读不到 Wi-Fi 或切换失败

| 系统 | 先检查 |
| --- | --- |
| Windows | 无线网卡已启用。若提示访问被拒绝，检查位置服务及桌面应用权限 |
| macOS | 应用有读取 Wi-Fi 所需的定位授权。先在系统设置里确认可以手动重连 |
| Linux | NetworkManager 管理无线网卡，当前用户有权操作保存的连接 |

名称区分大小写。“添加网络”只把名称加入助手，Wi-Fi 口令仍需先由系统保存。启用信号优先时，上移和下移按钮会停用。手动连到无关的 Wi-Fi 后，助手不会把它当作校园网接管。

<a id="login"></a>
## 等待校园网认证

[![校园内网仍连着，正在确认门户提交结果](images/waiting.png)](images/waiting.png)

1. 检查“当前模式”是否为自动恢复，自动认证是否开启，配置是否已保存。
2. 确认连接的是受信任的校园 Wi-Fi，本机填入了正确账号。若在线设备已达上限，请先退出不再使用的设备。
3. Windows 需要 Edge。Mac 和 Linux 需要可用的 Chrome、Edge 或 Chromium。门户没有出现、地址或表单不匹配时，助手不会盲目提交。
4. 遇到验证码、协议确认或账号异常，请通过系统提供的登录入口手动处理。同一次失败不会循环提交。连续两次自动认证之间至少有五分钟间隔。

更改等待时间只改变切换前等待多久。设备上限和验证码仍由门户决定。

<a id="scope"></a>
## 外网为什么也可以是工作网络

网络类型取决于校园 SSID。工作网络包括校园 Wi-Fi 和你加入的备用 Wi-Fi。私人路由器的两个频段都属于外网，加入备用列表后都会显示工作网络。能否上网另外检测。[查看对照图](images/external.png)

<a id="remote"></a>
## 可以上网，却无法远程

检查主机是否已切到私人外网，新的 IP 是否仍能通过校园 VPN 或跳板机访问。若必须保留校园路径，请按[校内 SSH 配置](remote.md#ssh)调整。主机睡眠、远程服务停止或用户已经注销也会导致失联。仅在随身电脑上安装助手，无法接管已离线的工位。

<a id="uu"></a>
## UU 远程的启动和暂停

- **想主动退出**时，先在 UU 页点“暂停 1 小时”。长期关闭请取消自动启动并保存。
- **提示未找到或签名校验失败**时，先核对本机安装情况。Windows 可自动识别或手动指定网易签名的 `GameViewer.exe`。Mac 检查 `/Applications/UURemote.app`。Linux 只支持部分系统级原生桌面安装。识别失败请关闭该选项，仍可监控 Wi-Fi。[查看识别范围](../portable/README.md#uu)
- **没有立刻重新打开**时，检查监控状态、暂停时间和重试限制。缩到托盘的进程仍视为运行中。
- **客户端运行但无法连入**时，确认账号、无人值守权限和网络。助手不代为登录 UU，也不会强制结束已有进程。

<a id="monitor"></a>
## 速度和后台状态

打开概览后，需要两次计数才能计算速度。无连接或缺少读取权限时可能显示空值。速率来自无线网卡，包含局域网流量，最小化或离开概览会暂停采样。

关窗口后监控继续运行。首页的电源按钮可停止监控，也会停止 UU 检查。仅希望暂停认证和换网，请改成只观察并保存。Windows 如启用登录自启，下次登录会按保存的配置启动。Mac 与 Linux 手动停止后会保持停用，需重新点击“保存并启动”。

仍未解决时，请先看[脱敏清单](privacy.md#report)，再[提交问题](https://github.com/PengyuLaider/WUT-Link/issues/new/choose)。
