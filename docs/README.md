<p align="center">
  <a href="../README.md"><img src="images/wut-link.svg" width="46" height="46" alt="WUT Link"></a><br>
  <a href="../README.md"><b>WUT Link</b></a>　|　<b>手册</b> · <a href="download.md">下载</a> · <a href="../Desktop/README.md">Windows</a> · <a href="../portable/README.md">Mac 与 Linux</a> · <a href="remote.md">远程工位</a> · <a href="faq.md">排查</a> · <a href="privacy.md">隐私</a> · <a href="development.md">开发</a> · <a href="../CHANGELOG.md">更新</a>
</p>

# 使用手册

<p align="center">
  <a href="https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0-Setup.zip"><img width="31%" src="images/get-windows.svg" alt="Windows 3.0.0 · 下载安装向导 ZIP"></a>
  <a href="download.md#mac"><img width="31%" src="images/get-macos.svg" alt="macOS 3.0.0 · 选择 Apple 芯片或 Intel 版本"></a>
  <a href="download.md#linux"><img width="31%" src="images/get-linux.svg" alt="Linux 3.0.0 · 选择 DEB 或通用压缩包"></a>
</p>

在家用笔记本远程访问实验室时，请把助手装在**实验室的工位电脑**上。这样即便远程会话断开，工位也能在本机尝试重新认证。

| 你准备做什么 | 从这里开始 |
| --- | --- |
| 我第一次安装 | [按平台选包](download.md) · [核对 SHA-256](download.md#verify) |
| 配好 Windows 工位 | [从安装到保存并启动](../Desktop/README.md) · [液态玻璃外观](../Desktop/README.md#settings) |
| 用 Mac 或 Linux 桌面 | [界面导览](#portable) · [macOS](../portable/README.md#mac) · [Linux](../portable/README.md#linux) |
| SSH 到没有图形桌面的服务器 | [终端配置](../portable/README.md#server) · [保留校内路径](remote.md#ssh) |
| UU 远程有时会自己退出 | [Windows](../Desktop/README.md#uu) · [Mac 与 Linux](../portable/README.md#uu) · [离开工位前检查](remote.md#check) |
| 网络有问题 | [从状态找原因](faq.md) · [准备脱敏反馈](privacy.md#report) |
| 准备给同学安装 | [分享范围](download.md#share) · [数据与权限](privacy.md) |
| 参与维护 | [本地构建与验证](development.md) · [更新记录](../CHANGELOG.md) |

## 先读懂首页

[![演示场景，Wi-Fi 已经连接，互联网授权正在恢复](images/waiting.png)](images/waiting.png)

图中 Wi-Fi 仍为 **WHUT-WLAN**，网络类型仍为 **校园内网**。左下角“互联网访问”暂不可用。右侧的“UU 远程运行中”仅说明客户端进程在运行。等待认证完成后，还需要从另一端确认能否访问。

| 首页显示 | 含义 |
| --- | --- |
| 校园内网 / 外网 | 当前 SSID 是否与配置的校园 Wi-Fi 名称完全相同 |
| 工作网络 / 普通网络 | 是否为配置的校园网或备用网络 |
| 可上网 / 暂不可用 / 未检测 | 最近一次互联网检测结果 |
| 当前模式 | 后台正在使用的恢复策略，和未保存的设置可能不同 |

<a id="portable"></a>
## Mac 与 Linux 界面导览

下面是 Linux DEB 在虚拟桌面中的实际运行画面，使用示例网络和流量。macOS 共用五个页面。点击图片可放大查看。

| [浅色概览](images/linux-overview.png) | [深色概览](images/linux-overview-dark.png) |
| --- | --- |
| [![浅色概览](images/linux-overview.png)](images/linux-overview.png) | [![深色概览](images/linux-overview-dark.png)](images/linux-overview-dark.png) |

| 页面 | 建议先检查 | 浅色 | 深色 |
| --- | --- | --- | --- |
| 校园网认证 | 用自己的账号，确认等待时间 | [查看](images/linux-campus.png) | [查看](images/linux-campus-dark.png) |
| 备用 Wi-Fi | 远程访问必须留在校内时，留空列表并关闭其他已保存网络 | [查看](images/linux-backup.png) | [查看](images/linux-backup-dark.png) |
| UU 远程 | 确认识别结果，需要时单独启用。图中未安装，网络监控仍可工作 | [查看](images/linux-remote.png) | [查看](images/linux-remote-dark.png) |
| 设置 | 可调整通透度、允许自动恢复、迁移规则或清除凭据 | [查看](images/linux-settings.png) | [查看](images/linux-settings-dark.png) |

[Apple 芯片和 Intel 安装](download.md#mac) · [Linux 桌面安装](download.md#linux) · [无桌面部署](../portable/README.md#server) · [UU 识别范围](../portable/README.md#uu)

[回到项目首页](../README.md) · [下一步，选择安装包](download.md)
