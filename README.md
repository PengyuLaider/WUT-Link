<p align="center">
  <img width="100%" src="docs/images/cover.png" alt="WUT Link · 武理校园网助手">
</p>

<h3 align="center">人已离校，工位电脑却被校园网挤下线了？</h3>
<p align="center">在被远程访问的那台电脑上运行 WUT Link。校园网要求重新登录时，它会在本机尝试认证，超时后按你的选择处理备用 Wi-Fi。</p>

<p align="center">
  <a href="https://github.com/PengyuLaider/WUT-Link/releases/latest"><img alt="发行版本" src="https://img.shields.io/github/v/release/PengyuLaider/WUT-Link?label=Release&amp;color=1467a3&amp;style=flat-square"></a>
  <a href="https://github.com/PengyuLaider/WUT-Link/actions/workflows/desktop.yml"><img alt="Linux 与 macOS 构建" src="https://github.com/PengyuLaider/WUT-Link/actions/workflows/desktop.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/PengyuLaider/WUT-Link/releases"><img alt="附件下载量" src="https://img.shields.io/github/downloads/PengyuLaider/WUT-Link/total?label=Downloads&amp;color=087f75&amp;style=flat-square"></a>
</p>
<p align="center">
  <a href="#download">下载安装</a>　·　<a href="#scenario">远程场景</a>　·　<a href="#preview">界面预览</a>　·　<a href="#setup">初次配置</a>　·　<a href="#guide">排查问题</a>　·　<a href="#build">开发与验证</a>
</p>

<a id="download"></a>
## 下载 WUT Link 2.2.0

| 系统 | 选择安装包 | 适用环境 |
| :--- | :--- | :--- |
| **Windows** | [安装向导 ZIP][win]　·　[独立 MSI][msi] | Windows 10 / 11，支持当前用户或整机安装 |
| **macOS** | [Apple 芯片][arm]　·　[Intel 芯片][intel] | Mac 桌面应用，内含 Python 运行环境 |
| **Linux** | [Debian / Ubuntu][deb]　·　[通用压缩包][tgz] | NetworkManager，支持桌面与无界面运行 |

[发行说明][release]　·　[SHA-256 校验清单][sums]　·　[Linux 与 Mac 使用手册](portable/README.md)　·　[Windows 安装说明](Desktop/安装说明.txt)

预设武汉理工大学 `WHUT-WLAN`。**安装包内没有账号、密码或私人 Wi-Fi 名称**。每位使用者需在自己的设备上配置。个人维护的社区项目，与学校官方服务无隶属关系。

<a id="scenario"></a>
## 远程工位为什么会失联

假设你离开实验室后，正通过远程桌面操作工位，或通过 SSH 查看服务器上的训练任务。此时手机登录了同一个校园网账号。如果在线设备数达到上限，工位原来的认证会话可能失效。系统仍显示连着 Wi-Fi，远程连接却断了。原本要有人走到电脑前，点开登录页重新认证。

<img src="docs/images/workstation.svg" width="100%" alt="示意图。校外电脑与工位失联后，工位上的 WUT Link 本地尝试登录，成功后复查。超时可留在校内，或按配置改用外网。">

**先确认你的远程连接依赖哪条网络。** 两种看起来相似的失联，适合的配置不同。

| 使用场景 | 建议设置 | 需要留意 |
| --- | --- | --- |
| 从校园 VPN 或校内跳板机 SSH 到实验室服务器 | 启用自动认证，备用列表留空，关闭尝试其他网络 | 保留校园 Wi-Fi。切到私人路由器后，原校内 IP 可能不再可达。 |
| 用能够跨网重连的远程工具访问工位电脑 | 启用自动认证，按顺序加入工位附近的私人 Wi-Fi | 超时后可以恢复互联网。请提前确认远程工具允许无人值守并能重新上线。 |
| 长时间训练、下载、开会 | 不希望换网时，选择只观察 | 继续检测互联网，暂停自动登录和主动换网。 |
| 多台设备共用一个校园账号 | 先在不用的设备上退出，再给工位预留名额 | 助手遵守门户限制，不增加在线名额，也不操作其他设备。 |

> [!IMPORTANT]
> 助手必须预先装在**被访问的主机**上，并保持运行。主机休眠、关机、用户会话已结束、纯有线网络，或远程服务本身停止时，请准备另一条管理途径。已经断开的 SSH 或桌面会话可能需要你从远端重新连接。

<a id="preview"></a>
## 界面预览

<table>
  <tr>
    <td width="50%"><a href="docs/images/overview.png"><img src="docs/images/overview.png" alt="浅色连接概览，WHUT-WLAN 为校园内网"></a></td>
    <td width="50%"><a href="docs/images/external.png"><img src="docs/images/external.png" alt="深色连接概览，私人 Wi-Fi 为外网和工作网络"></a></td>
  </tr>
  <tr>
    <td align="center"><b>校园内网</b> · 即使需要认证也保留内网标识</td>
    <td align="center"><b>私人外网</b> · 可以同时是工作网络</td>
  </tr>
  <tr>
    <td><a href="docs/images/campus.png"><img src="docs/images/campus.png" alt="校园网配置，空白账号与密码"></a></td>
    <td><a href="docs/images/backup.png"><img src="docs/images/backup.png" alt="备用网络排序与信号优先"></a></td>
  </tr>
  <tr><td align="center"><b>校园网认证</b> · 使用自己的账号</td><td align="center"><b>备用网络</b> · 自定义 Wi-Fi 名称与顺序</td></tr>
</table>

<details>
<summary><b>展开查看 Windows 的外观、登录自启和配置导出</b></summary>

![浅色、深色、跟随系统、后台运行和配置迁移](docs/images/settings.png)

</details>

截图来自 Windows 版的离屏渲染，使用示例数据。Mac 与 Linux 共用精简设置窗口，Linux 另有终端入口。界面中的三个状态分别回答不同的问题。

| 当前连接 | 网络类型 | 互联网访问 | 工作状态 |
| --- | --- | --- | --- |
| `WHUT-WLAN`，认证已失效 | 校园内网 | 不可用 | 工作网络 |
| `WHUT-WLAN`，认证成功并通过检测 | 校园内网 | 可上网 | 工作网络 |
| `Home-5G`，已列入备用 | 外网 | 以检测结果为准 | 工作网络 |
| 其他手动连接的 Wi-Fi | 外网 | 不主动接管 | 非工作网络 |

<a id="setup"></a>
## 第一次使用

1. **在目标主机上安装。** Windows 完整解压 ZIP 并运行 `WUT-Link-Setup.exe`。Mac 根据芯片选择 ZIP，解压后将应用移入“应用程序”。Debian 或 Ubuntu 可执行 `sudo apt install ./wut-link_2.2.0_all.deb`。无图形桌面请看 [Linux 终端配置](portable/README.md#server)。
2. **先让操作系统记住 Wi-Fi。** 在目标电脑连接一次校园网和需要的备用网络。私人 Wi-Fi 密码由系统管理，同一路由器的两个频段可分别填入，优先使用排在前面的名称。
3. **填写本人的校园账号和密码。** 保留 `WHUT-WLAN`，开启自动认证。默认等待 120 秒，可调为 30 至 300 秒。自动认证依赖 Windows 的 Edge，或 Linux、Mac 上已安装的受支持 Chromium 系浏览器。需要验证码时请手动完成。
4. **先观察，再启用自动恢复。** 先确认显示的网络类型正确。准备好允许切换后再启用自动恢复，保存并启动监控。需要长期运行时开启用户登录自启。桌面自启依赖该用户登录。
5. **离开现场前做一次演练。** 在没有进行重要传输时，从另一台电脑确认远程连接。若允许切换外网，请先在目标电脑手动切到备用 Wi-Fi，验证远程工具能否重连，再恢复原来的网络。

### 功能对照

| 功能 | Windows | macOS | Linux |
| --- | :---: | :---: | :---: |
| 校园网认证、检测与备用切换 | ✓ | ✓ | ✓ |
| 工作状态、只观察、用户登录自启 | ✓ | ✓ | ✓ |
| 自定义私人 Wi-Fi 优先级 | 列表或信号强度 | 列表 | 列表 |
| 登录凭据 | 当前用户 DPAPI | 钥匙串 | Secret Service 或终端临时输入 |
| 运行方式 | WPF 桌面 | 桌面应用 | 桌面或终端 |
| 整机安装向导、导入导出、主题选择 | ✓ | — | — |

### 一次重新认证是怎样发生的

```mermaid
flowchart TD
    A["监控已配置的工作 Wi-Fi"] --> B{"连续三轮都无法上网？"}
    B -->|否| A
    B -->|是| C{"当前是校园网？"}
    C -->|是| D["等待当前连接返回武理门户"]
    D --> E["核对地址、表单与 Wi-Fi，尝试一次登录"]
    E --> F{"复查互联网"}
    F -->|成功| G["留在校园网，远端可尝试重连"]
    F -->|超时| H{"有可用的已保存备用网络？"}
    H -->|有| I["按配置换网并复查"]
    H -->|无| J["保持当前连接，继续观察"]
    C -->|否| K["尝试回到校园网，再看其余备用"]
```

上图假设已开启自动恢复和自动认证。约每 8 秒检测一次，实际耗时包含请求和系统响应。无线链路直接断开时先等待约 6 秒。重复认证尝试至少间隔 5 分钟，同一次持续失败不会反复提交密码。检测可以上网只代表探测成功，程序不会去探测你的 SSH 端口或远程桌面。

<a id="guide"></a>
## 常见问题

<details>
<summary><b>被挤下线后，为什么没有马上恢复？</b></summary>

设备上限只是可能的原因之一。先检查名额、账号状态和门户是否要求验证码。只有当前 Wi-Fi 和武理门户的地址、路径、字段都匹配时才会尝试提交。如果没有收到认证页，助手等待设定时间后按备用规则处理。不要在多台设备上同时抢占同一个账号的名额。

</details>

<details>
<summary><b>显示可上网，为什么远程桌面仍然进不去？</b></summary>

检查主机是否切到了外网、校内地址是否变化、远程服务是否仍在运行，以及你的校内访问路径是否有效。必须保留校内路径的主机，不要配置外网备用。故障发生以后才在自己随身的电脑上安装助手，无法接管已经失联的主机。

</details>

<details>
<summary><b>读不到 Wi-Fi 或切换失败怎么办？</b></summary>

Windows 检查位置服务和桌面应用权限，Mac 检查定位授权。Linux 检查 NetworkManager 是否管理无线设备，以及当前用户能否切换已保存网络。先在系统里验证能正常连接。Mac 与 Linux 的自动登录需要另装 Chrome、Edge 或受支持的 Chromium。

</details>

<details>
<summary><b>能发给同学使用吗？</b></summary>

直接分享 [GitHub 发行包][release] 即可。请勿发送自己的数据目录、登录截图、认证跳转链接、钥匙串内容或运行日志。Windows 导出的配置不含凭据，默认也省略私人 Wi-Fi 名称。提交问题时请遮住个人信息和 IP 地址。

</details>

> [!WARNING]
> 武理门户可能使用 HTTP。仅在可信的校园 Wi-Fi 上启用自动认证。Windows 安装包没有商业代码签名，Mac 版本未经过 Apple 公证。建议从本仓库下载并核对 [SHA-256][sums]。遇到安全软件告警时先暂停安装，保留检测名和文件哈希用于排查。

<a id="build"></a>
## 开发与验证

**v2.2.0 验证记录**　[Linux 和两种 Mac 构建通过](https://github.com/PengyuLaider/WUT-Link/actions/runs/49715219809) · [Intel 发布包任务](https://github.com/PengyuLaider/WUT-Link/actions/runs/49716457749/job/153149262616)

Windows 版覆盖 19 个模拟恢复场景，Linux 与 macOS 版各运行 17 个隔离测试，另有登录表单检查。已核对 6 个安装包的 SHA-256 和公开下载响应。尚未使用真实校园账号进行掉线、重新认证和远程重连测试。

| 入口 | 内容 |
| --- | --- |
| [Windows 桌面](Desktop) · [网络监控](Watch-Wifi.ps1) | WPF、Windows Installer、无线查询、门户和恢复策略 |
| [Linux / macOS 客户端](portable) | 共用恢复逻辑、系统网络适配、桌面窗口与命令行 |
| [测试代码](tests) · [自动构建](https://github.com/PengyuLaider/WUT-Link/actions/workflows/desktop.yml) | 模拟无线网卡、延迟认证页、连续掉线、验证码及安装包检查 |
| [提交问题](https://github.com/PengyuLaider/WUT-Link/issues/new/choose) | 请附系统、版本、预期行为与已脱敏的复现步骤 |

<details>
<summary><b>本地构建和离线测试命令</b></summary>

Windows 需 .NET Framework 4.8、PowerShell 5.1、带 msilib 的 Python 3.9–3.12、Pillow 和 Node.js。在仓库根目录运行以下命令。

~~~powershell
python -m pip install Pillow
python -B .\Desktop\build_installer.py
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File .\tests\Test-Recovery.ps1
node .\tests\Test-PortalDom.js
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File .\tests\Test-PortalTransport.ps1
~~~

Linux 与 macOS 的共用逻辑使用 Python 3.10 或更新版本。构建步骤见 [客户端手册](portable/README.md) 与 [工作流](.github/workflows/desktop.yml)。

~~~sh
python3 -B -m unittest discover -s tests -p 'test_*.py'
~~~

</details>

[win]: https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/WUT-Link-2.2.0-Setup.zip
[msi]: https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/WUT-Link-2.2.0.msi
[arm]: https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/WUT-Link-2.2.0-macOS-arm64.zip
[intel]: https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/WUT-Link-2.2.0-macOS-x86_64.zip
[deb]: https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/wut-link_2.2.0_all.deb
[tgz]: https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/WUT-Link-2.2.0-Linux.tar.gz
[release]: https://github.com/PengyuLaider/WUT-Link/releases/tag/v2.2.0
[sums]: https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/SHA256SUMS.txt
