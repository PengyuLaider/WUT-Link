<p align="center">
  <a href="../README.md"><img src="../docs/images/wut-link.svg" width="46" height="46" alt="WUT Link"></a><br>
  <a href="../README.md"><b>WUT Link</b></a>　|　<a href="../docs/README.md">手册</a> · <a href="../docs/download.md">下载</a> · <b>Windows</b> · <a href="../portable/README.md">Mac 与 Linux</a> · <a href="../docs/remote.md">远程工位</a> · <a href="../docs/faq.md">排查</a> · <a href="../docs/privacy.md">隐私</a> · <a href="../docs/development.md">开发</a> · <a href="../CHANGELOG.md">更新</a>
</p>

# Windows 3.0.0 · 界面导览

[下载安装包](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0-Setup.zip) · [安装与升级](../docs/download.md#windows) · [原始安装说明](安装说明.txt) · [常见问题](../docs/faq.md)

首次使用，请先到[校园网认证](#campus)填写账号，再决定是否加入[备用 Wi-Fi](#backup)。远程工位可额外启用 [UU 远程](#uu)。最后检查[启动方式](#settings)，点击“保存并启动”。

以下截图来自 Windows 安装包中的客户端，采用演示网络和模拟读数。可跟随 GitHub 的深浅色主题显示。

<a id="overview"></a>
## 01　连接概览

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../docs/images/overview-dark.png">
    <img src="../docs/images/overview.png" width="92%" alt="Wi-Fi、网速、连接详情与快捷控制">
  </picture>
  <br><sub><a href="../docs/images/overview.png">放大浅色图</a> · <a href="../docs/images/overview-dark.png">放大深色图</a></sub>
</p>

- **左上角**显示 Wi-Fi 名称、网络类型与工作状态。电源按钮可以停止本次监控，也能保存配置并重新启动。停止监控时，已经连上的 Wi-Fi 和正在运行的 UU 都会保留。
- **两张速率卡**每两秒读取当前无线网卡收发字节数，显示最近 30 次采样的曲线和峰值。会包含局域网流量。最小化或离开概览页会暂停采样，切换网络会清空曲线。
- **中间的快捷开关**与详情页同步。编辑后点击“保存并启动”才会应用。请以左下“当前模式”为准。
- **右下角**可进入校园网、备用网络和 UU 配置。窄屏下会[自动收起侧栏](../docs/images/compact.png)。

<a id="campus"></a>
## 02　校园网认证

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../docs/images/campus-dark.png">
    <img src="../docs/images/campus.png" width="92%" alt="校园网账号、密码与认证超时时间">
  </picture>
  <br><sub><a href="../docs/images/campus.png">放大浅色图</a> · <a href="../docs/images/campus-dark.png">放大深色图</a></sub>
</p>

1. 先在 Windows 中连接并保存 `WHUT-WLAN`，确认校园网可信。自动认证针对武理门户，修改名称并不能适配其他学校的认证系统。
2. 打开自动填写选项，在本机输入本人的校园账号和密码。沿用已保存的同一账号时可以留空密码。
3. 等待时间默认 120 秒，可设 30 至 300 秒。遇到验证码或设备数限制，请到门户完成操作。不要将带动态参数的登录链接写进配置或发到公开问题中。

[等待认证时的主页](../docs/images/waiting.png) · [为什么仍显示校园内网](../docs/README.md)

<a id="backup"></a>
## 03　备用 Wi-Fi

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../docs/images/backup.png">
    <img src="../docs/images/backup-light.png" width="92%" alt="添加、排列和选择私人 Wi-Fi">
  </picture>
  <br><sub><a href="../docs/images/backup-light.png">放大浅色图</a> · <a href="../docs/images/backup.png">放大深色图</a></sub>
</p>

先通过 Windows 保存备用网络密码。在助手中输入完整名称并点“添加网络”，也可以从附近已保存的网络选择。同一台路由器的 5 GHz 和 2.4 GHz 名称可分别加入，两个频段都属于外网。

| 想要的行为 | 选择 |
| --- | --- |
| 先连 5 GHz，再试 2.4 GHz | 关闭信号优先，将 5 GHz 名称上移到首位 |
| 优先连信号强的网络 | 打开信号优先，列表顺序暂不生效 |
| 只允许指定网络 | 关闭“列表用尽后，继续尝试附近其他已保存的网络” |
| 保留校内 SSH 路径 | 清空备用列表，同时关闭尝试其他已保存网络 |

[查看切到私人外网后的状态](../docs/images/external.png)

<a id="uu"></a>
## 04　UU 远程

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../docs/images/uu-remote-dark.png">
    <img src="../docs/images/uu-remote.png" width="92%" alt="UU 客户端状态、暂停一小时和启动器选择">
  </picture>
  <br><sub><a href="../docs/images/uu-remote.png">放大浅色图</a> · <a href="../docs/images/uu-remote-dark.png">放大深色图</a></sub>
</p>

在被控电脑上先安装并登录网易 UU 远程，确认另一台设备能连入。打开“监控启动时打开 UU 远程，退出后自动重启”和“登录 Windows 后自动启动监控”，保存并启动。新安装默认不启用 UU 恢复。

| 情况 | 助手的处理 |
| --- | --- |
| UU 正在运行或缩到托盘 | 不重复启动 |
| 连续两次检测不到主程序 | 尝试打开通过网易签名检查的本机启动器，每约 10 秒检查一次 |
| 程序反复退出 | 两次尝试至少间隔 60 秒，滚动 10 分钟内最多尝试 3 次 |
| 想主动退出 UU | 先点“暂停 1 小时”，需要时点“立即恢复”。Wi-Fi 监控照常运行 |
| 换了安装目录 | 点“自动识别”，或手动选择安装目录的 `GameViewer.exe`，然后保存 |

助手不代填 UU 密码，不更改无人值守权限，也不会强制重启卡住的进程。“运行中”表示检测到客户端。是否能远程连入，请用另一台设备确认。

<a id="settings"></a>
## 05　设置

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../docs/images/settings-dark.png">
    <img src="../docs/images/settings.png" width="92%" alt="外观、自启与配置迁移">
  </picture>
  <br><sub><a href="../docs/images/settings.png">放大浅色图</a> · <a href="../docs/images/settings-dark.png">放大深色图</a></sub>
</p>

**外观**即时生效。右上角可快速切换深浅色，设置页可选跟随系统。通透度调节的是应用内背景的玻璃效果。只需把滑块向左移，就能获得更实的底色。

**后台监控**在保存后生效。只观察模式仍检测联网状态，暂停自动认证与换网。独立开启的 UU 检查仍会运行。关闭窗口不会停止本次监控。

**配置导出**默认省略私人网络名称，不含校园账号、密码、UU 选项及程序路径。导入后检查规则，再保存。卸载默认保留个人配置。如需移除账号与运行记录，请在卸载前使用“清除本机配置”。

[排查问题](../docs/faq.md) · [数据和权限](../docs/privacy.md) · [返回项目首页](../README.md)
