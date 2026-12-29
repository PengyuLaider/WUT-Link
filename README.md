<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/masthead-dark.svg">
  <img src="docs/images/masthead.svg" width="100%" alt="WUT Link · 武理校园网助手">
</picture>

<p align="center"><b>简体中文</b> · <a href="README.en.md">English</a>　 |　 <a href="docs/README.md">使用手册</a> · <a href="CHANGELOG.md">版本记录</a> · <a href="https://github.com/PengyuLaider/WUT-Link/issues/new/choose">反馈问题</a></p>

<h2 align="center">Wi-Fi 还连着，实验室电脑却失联了？</h2>

<p align="center">
  把 <b>WUT Link</b> 装在被远程访问的电脑上。武理校园网要求重新登录时，助手会在本机尝试认证。<br>
  超时后可以留在校园内网，或切换到你选好的备用 Wi-Fi。还可以单独开启 UU 远程退出后的自动重启。
</p>

<p align="center">
  <a href="https://github.com/PengyuLaider/WUT-Link/releases/tag/v3.0.0"><img alt="Release" src="https://img.shields.io/github/v/release/PengyuLaider/WUT-Link?style=flat-square&amp;color=3264e7&amp;label=release"></a>
  <a href="https://github.com/PengyuLaider/WUT-Link/actions/workflows/desktop.yml"><img alt="Linux 与 macOS 构建" src="https://github.com/PengyuLaider/WUT-Link/actions/workflows/desktop.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/PengyuLaider/WUT-Link/releases"><img alt="安装包下载量" src="https://img.shields.io/github/downloads/PengyuLaider/WUT-Link/total?style=flat-square&amp;color=078779&amp;label=downloads"></a>
</p>

<a id="download"></a>
<p align="center">
  <a href="https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0-Setup.zip"><img width="31%" src="docs/images/get-windows.svg" alt="Windows 3.0.0 · 下载安装向导 ZIP"></a>
  <a href="docs/download.md#mac"><img width="31%" src="docs/images/get-macos.svg" alt="macOS 3.0.0 · 选择 Apple 芯片或 Intel 版本"></a>
  <a href="docs/download.md#linux"><img width="31%" src="docs/images/get-linux.svg" alt="Linux 3.0.0 · 选择 DEB 或通用压缩包"></a>
</p>

<p align="center">
  <a href="docs/download.md"><b>全部安装包与校验值</b></a>　·　<a href="#setup">快速开始</a>　·　<a href="#scenario">远程场景</a>　·　<a href="docs/faq.md">故障排查</a>　·　<a href="docs/development.md">源码构建</a>
</p>

<a id="preview"></a>
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/overview-dark.png">
    <img width="95%" src="docs/images/overview.png" alt="Windows 3.0.0 · 校园内网、网卡速度、自动认证与 UU 远程状态，使用演示数据">
  </picture>
</p>

<p align="center"><sub>Windows 3.0.0 · 程序离屏渲染，网络和速度为演示数据　|　<a href="docs/images/overview.png">浅色</a> · <a href="docs/images/overview-dark.png">深色</a> · <a href="docs/images/compact.png">窄屏</a> · <a href="Desktop/README.md">Windows 导览</a> · <a href="docs/README.md#portable">Mac 与 Linux 导览</a></sub></p>

## 在这台电脑上，我能做什么

<table>
<tr>
<td width="50%" valign="top"><a href="Desktop/README.md#campus"><img src="docs/images/campus.png" alt="校园网认证设置，账号与密码留空"></a><br><b>校园网重新认证</b><br>预设 WHUT-WLAN。填写自己的账号，选择等待时间。遇到验证码时需手动完成。</td>
<td width="50%" valign="top"><a href="Desktop/README.md#backup"><img src="docs/images/backup.png" alt="已保存的私人网络与切换优先级"></a><br><b>切换备用网络</b><br>把私人路由器的两个频段分别加入列表。三端都可按顺序或信号强度选择。</td>
</tr>
<tr>
<td valign="top"><a href="Desktop/README.md#uu"><img src="docs/images/uu-remote-dark.png" alt="UU 远程运行状态和暂停按钮"></a><br><b>UU 远程意外退出</b><br>识别到受支持的安装后，可在客户端退出时重新启动。主动退出前，先暂停一小时。</td>
<td valign="top"><a href="Desktop/README.md#settings"><img src="docs/images/settings.png" alt="外观、监控与配置导出设置"></a><br><b>跑训练或开会期间</b><br>选“只观察”并保存，暂停自动认证和换网。已开启的 UU 进程检查会继续。</td>
</tr>
</table>

<a id="setup"></a>
## 第一次使用

1. **安装到工位或服务器。** [Windows ZIP](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0-Setup.zip) 完整解压后运行 `WUT-Link-Setup.exe`。Mac 选择[对应芯片版本](docs/download.md#mac)。Linux 可用 [DEB 或通用包](docs/download.md#linux)，也有[无桌面用法](portable/README.md#server)。
2. **先在系统中保存 Wi-Fi。** 连接一次 `WHUT-WLAN` 和可用的备用网络。要保留校内 IP 访问路径时，按下表选配置。
3. **填写本人校园账号，检查恢复策略。** 启用自动认证前确认是可信的校园网。默认等待 120 秒，可设 30 至 300 秒。确认可以换网后，选择“自动恢复”并点击“保存并启动”。
4. **离开前从另一台设备连一次。** 确认目标机不会休眠、用户会话可持续、远程工具可以重新连接。要让 UU 自动重启，请先确认本机已识别客户端，再单独启用。

<a id="scenario"></a>
## 同样是失联，为什么要选不同设置

手机登录同一个账号后，工位的校园网会话可能因在线设备上限而失效。此时它仍连着 Wi-Fi，校外却连不回来。先弄清远程工具靠哪条路径访问主机。

[![工位掉线后，助手在本机重新认证，并按规则选择保留内网或切到外网](docs/images/workstation.svg)](docs/remote.md)

| 你从哪里连回来 | 推荐设置 | 需要提前确认 |
| --- | --- | --- |
| 校内跳板机或 VPN → SSH | [只保留校园内网](docs/remote.md#ssh) | 备用列表留空，关闭尝试其他已保存网络 |
| 校外电脑 → UU 远程 | [允许切换备用外网](docs/remote.md#uu) | 切网后 UU 能重新上线，无人值守授权已完成 |
| 电脑正跑训练或传文件 | [只观察](docs/remote.md#observe) | 继续检测，暂停助手主动登录和切网 |

> [!IMPORTANT]
> 连上配置的校园 Wi-Fi 就会显示**校园内网**。私人 Wi-Fi 始终显示**外网**，加入备用列表后也属于**工作网络**。“可上网”表示最近的联网检测成功。能否访问 SSH 或远程桌面还需单独验证。

<a id="platforms"></a>
## 选哪个版本

| 功能 | [Windows 3.0.0](Desktop/README.md) | [macOS 3.0.0](portable/README.md#mac) | [Linux 3.0.0](portable/README.md#linux) |
| --- | --- | --- | --- |
| 武理认证、备用切换、只观察 | 支持 | 支持 | 支持 |
| 备用 Wi-Fi 选择 | 顺序或信号 | 顺序或信号 | 顺序或信号 |
| 账号保存 | Windows DPAPI | 钥匙串 | Secret Service 或终端临时输入 |
| 五页玻璃界面与实时网速 | 支持 | 支持 | 桌面支持，另有终端模式 |
| 网络规则导入与导出 | 支持 | 支持 | 桌面支持 |
| UU 退出后重启 | [签名客户端](Desktop/README.md#uu) | [系统应用目录](portable/README.md#uu) | [限可识别的系统级原生桌面安装](portable/README.md#uu) |

### Mac 与 Linux 的新界面

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/linux-overview-dark.png">
  <img width="100%" src="docs/images/linux-overview.png" alt="Linux 3.0.0 实际应用的连接概览与收发曲线，演示数据">
</picture>

[查看五页深浅色截图](docs/README.md#portable) · [Mac 与 Linux 使用说明](portable/README.md#configure) · [Linux 服务器部署](portable/README.md#server)

截图来自 Linux 虚拟桌面上的 3.0.0 安装包，使用模拟连接和速率。macOS 共用这套界面，系统授权与字体显示会有差异。

<a id="guide"></a>
## 帮助与隐私

- [为何没有立刻登录、无法切网或 UU 没启动](docs/faq.md) · [门户与凭据如何处理](docs/privacy.md)
- [分享给同学](docs/download.md#share) · [版本更新与回退](CHANGELOG.md) · [提交已脱敏的问题](https://github.com/PengyuLaider/WUT-Link/issues/new/choose)

WUT Link 是社区维护的武汉理工大学校园网工具，与校方无隶属关系。安装包不含校园账号、密码或私人网络名。校园门户可能使用 HTTP，请只在可信网络启用自动认证。助手不会增加设备名额。Windows 包未做发布者代码签名，macOS 包未公证，请先[核对校验值](docs/download.md#verify)。

<a id="build"></a>
## 开发与验证

[源码与本地测试](docs/development.md) · [Windows 桌面](Desktop) · [跨平台客户端](portable) · [构建记录](https://github.com/PengyuLaider/WUT-Link/actions/workflows/desktop.yml) · [本次变更](CHANGELOG.md)

Windows 3.0.0 已在一台 Windows 10 电脑上完成当前用户升级和无线网卡只读采样。19 个恢复场景使用模拟网络验证。门户、断网和 UU 异常退出均使用隔离测试，本次没有进行真实校园账号掉线重连演练。

[Linux、Apple 芯片和 Intel 三项构建](https://github.com/PengyuLaider/WUT-Link/actions/runs/52448236961)分别运行 30 项自动测试和模拟表单检查。Linux 另测五页交互、深浅色与窄窗口，Mac 检查应用签名和打包依赖。校园网认证、跨网重连和 UU 重启还需要在目标设备上实测。
