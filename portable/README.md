<p align="center">
  <a href="../README.md"><img src="../docs/images/wut-link.svg" width="46" height="46" alt="WUT Link"></a><br>
  <a href="../README.md"><b>WUT Link</b></a>　|　<a href="../docs/README.md">手册</a> · <a href="../docs/download.md">下载</a> · <a href="../Desktop/README.md">Windows</a> · <b>Mac 与 Linux</b> · <a href="../docs/remote.md">远程工位</a> · <a href="../docs/faq.md">排查</a> · <a href="../docs/privacy.md">隐私</a> · <a href="../docs/development.md">开发</a> · <a href="../CHANGELOG.md">更新</a>
</p>

# Linux 与 macOS · 2.2.0

[Debian / Ubuntu](https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/wut-link_2.2.0_all.deb) · [通用 Linux](https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/WUT-Link-2.2.0-Linux.tar.gz) · [Apple 芯片](https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/WUT-Link-2.2.0-macOS-arm64.zip) · [Intel Mac](https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/WUT-Link-2.2.0-macOS-x86_64.zip) · [校验值](https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/SHA256SUMS.txt)

| 环境 | 界面与入口 | 凭据 |
| --- | --- | --- |
| [Linux 桌面](#linux) | Tk 设置窗口 | Secret Service |
| [Linux 服务器](#server) | 交互式终端，支持前台运行 | 已解锁的 Secret Service 或临时输入 |
| [Mac](#mac) | 独立应用，按芯片选择 | macOS 钥匙串 |

2.2.0 提供校园网自动认证、备用网络和登录自启。Windows 3.0.0 的液态玻璃界面与 UU 进程恢复未包含在这两个版本中。

本程序需要安装在使用校园 Wi-Fi 的目标电脑上。仅处理已保存的 `WHUT-WLAN` 和你指定的私人网络。初始为只观察，账号、密码和备用列表留空。启用自动恢复前，请确认校园网可信，门户可能采用 HTTP。

<a id="linux"></a>
## Linux

需要 Python 3.10 以上、NetworkManager 管理的无线网卡、nmcli、curl。桌面窗口另需 Tk，保存账号需 libsecret-tools 及已解锁的 Secret Service。自动认证需要安装普通桌面版 Google Chrome、Chromium 或 Microsoft Edge。部分沙盒发行的浏览器可能阻止临时配置目录或管道通信。无需关闭浏览器沙盒。

Debian 12 或 Ubuntu 22.04 及以上可安装 deb 包。在安装包所在的目录运行以下命令。

~~~sh
sudo apt install ./wut-link_2.2.0_all.deb
wut-link
~~~

其他 Linux 发行版安装对应依赖后，将通用压缩包解压到长期保留的路径，执行以下命令。下文的 `wut-link` 可换成 `python3 /完整路径/wut_link.py`。

~~~sh
tar -xzf WUT-Link-2.2.0-Linux.tar.gz
cd WUT-Link-2.2.0-Linux
python3 wut_link.py
~~~

<a id="server"></a>
### 无图形桌面的 Linux 服务器

只适用于通过 NetworkManager 管理的 Wi-Fi 联网的机器。先以普通用户确认能连接已保存的网络。终端模式无需 Tk。请提前测试远程路径，在仍有现场控制或其他管理手段时部署。

~~~sh
wut-link --configure
wut-link --foreground --ask
~~~

- 首条命令依次询问备用名称、等待秒数、自动恢复和认证偏好。仅限校内的 SSH 服务建议留空备用列表。只观察时不会自动登录或换网。
- 如果没有桌面钥匙串，请在提示时拒绝保存凭据。第二条命令会在交互式终端读取账号和密码，保留在本次进程内。不要在命令行参数里写密码。可提前在目标机的 tmux 会话中启动，再分离该会话。重启或会话结束后需要重新输入。
- 若已有可用的 Secret Service 并保存过凭据，请运行 `wut-link --foreground`。在另一终端使用 `wut-link --status` 查看状态。用 `wut-link --stop` 停止监控，重新配置后再启动。切勿将用户名密码放入启动脚本。
- 首次现场确认 Wi-Fi、浏览器、系统网络授权及远程工具均可用。仅从 SSH 会话直接运行前台进程，SSH 中断时进程也可能结束。没有可用的无线网卡或只有网线时，请使用机房提供的带外管理方式。
- 无人值守前建议演练一次手动换网，确认远端还能连回主机。工具只判断互联网连通性，不会重启 SSH、修改防火墙或改变校园账号的设备数量限制。

<a id="mac"></a>
## macOS

下载 Apple 芯片或 Intel 对应的压缩包，解压并将 WUT Link.app 移入“应用程序”。建议在 macOS 14 或更新的版本上使用。应用打包了 Python、Tk 与系统框架适配。需另装 Google Chrome、Microsoft Edge 或 Chromium，安装位置应为系统或用户的 Applications 文件夹。

首次使用时允许应用获取定位权限，用于确认当前 Wi-Fi 名称。读取受限时会暂停自动操作。密码保存在当前用户的钥匙串中。首次访问钥匙串可能需要在现场授权。请先在系统设置中连接并保存要使用的 Wi-Fi，确认系统能使用已保存的密码重连。企业认证、未保存密码的加密网络和需要人工确认的系统弹窗可能阻止切换。

Mac 包仅做本地临时签名，没有 Developer ID 签名及 Apple 公证。如果系统阻止启动，请先确认来源和校验值，也可按下方步骤自行构建。不建议关闭安全保护。

<a id="configure"></a>
## 共同操作

1. 在“校园网认证”填入本人账号和密码并确认等待时间。下次两项留空会继续使用系统凭据。
2. 在“备用 Wi-Fi”按优先级每行写一个完整名称。名称区分大小写。列表中所有网络都标记为外网和工作网络。保留空列表即可让程序只尝试校园网。
3. 在“远程与启动”中选择是否允许自动认证和切换，按需要勾选用户登录自启，再点击“保存并启动”。关闭窗口不会停止监控。“停止监控”会保持停用，直到手动保存启动。
4. 若校园网在线后突然要求登录，连续检测失败三次才会寻找武理认证页。匹配门户并重新确认 Wi-Fi 后再提交。默认等待 120 秒。验证码等情况请手动处理。一次持续失败只会尝试一次，连续尝试至少间隔五分钟。
5. 新版升级前停止监控、关闭旧程序，替换后再保存启动。移除程序前可先取消自启并保存，然后点击“删除凭据”和“停止监控”。Linux 的桌面启动文件位于 `~/.config/autostart/wut-link.desktop`，Mac 的位于 `~/Library/LaunchAgents/io.github.pengyulaider.wut-link.plist`。桌面自启要求用户登录。

Linux 的规则和状态默认位于 `~/.config/wut-link`，遵循 XDG_CONFIG_HOME。Mac 存放在 `~/Library/Application Support/WUT Link`。本地状态包含无线网络名称，请勿分享。程序不会把校园网账号或运行数据发给 GitHub。连接检查使用 Microsoft Connect Test 和百度，门户发现还可能访问 1.1.1.1。只接受指定的武理门户地址与路径。网络名称和 HTTP 地址本身不能证明接入点可信。

<a id="build"></a>
## 从源码构建

在仓库根目录运行。Linux 打包需要 dpkg-deb，生成物在 dist。macOS 构建需要与目标架构一致且带 Tk 的 Python 3.12 和 Apple 命令行开发工具。

~~~sh
python3 -B -m unittest discover -s tests -p 'test_*.py'
node tests/portal-form.js

# Linux
python3 -B portable/build_linux.py

# macOS
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r portable/requirements-mac.txt
bash portable/build_mac.sh
~~~

测试使用虚拟时钟、模拟网卡、示例表单与本机匿名管道。打包检查不会登录校园网或尝试断开真实无线连接。

[校内 SSH 场景](../docs/remote.md#ssh) · [反馈前的脱敏清单](../docs/privacy.md#report) · [返回手册](../docs/README.md)
