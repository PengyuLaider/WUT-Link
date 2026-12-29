<p align="center">
  <a href="../README.md"><img src="images/wut-link.svg" width="46" height="46" alt="WUT Link"></a><br>
  <a href="../README.md"><b>WUT Link</b></a>　|　<a href="README.md">手册</a> · <b>下载</b> · <a href="../Desktop/README.md">Windows</a> · <a href="../portable/README.md">Mac 与 Linux</a> · <a href="remote.md">远程工位</a> · <a href="faq.md">排查</a> · <a href="privacy.md">隐私</a> · <a href="development.md">开发</a> · <a href="../CHANGELOG.md">更新</a>
</p>

# 下载与安装

Windows 最新版为 **3.0.0**。macOS 和 Linux 继续提供 **2.2.0**。请在需要自动恢复联网的电脑上安装。

| 系统 | 直接下载 | 选择建议 |
| --- | --- | --- |
| Windows 10 / 11 | [安装向导 ZIP](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0-Setup.zip) · [独立 MSI](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0.msi) | 常规安装选 ZIP，需要直接部署时选 MSI |
| macOS · Apple 芯片 | [arm64 应用 ZIP](https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/WUT-Link-2.2.0-macOS-arm64.zip) | “关于本机”显示 Apple M 系列芯片 |
| macOS · Intel | [x86_64 应用 ZIP](https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/WUT-Link-2.2.0-macOS-x86_64.zip) | “关于本机”显示 Intel 处理器 |
| Debian / Ubuntu | [DEB 安装包](https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/wut-link_2.2.0_all.deb) | NetworkManager 管理 Wi-Fi |
| 其他 Linux | [通用 tar.gz](https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/WUT-Link-2.2.0-Linux.tar.gz) | 已有 Python 3.10+、nmcli、curl |

[Windows 发行说明](https://github.com/PengyuLaider/WUT-Link/releases/tag/v3.0.0) · [Mac 与 Linux 发行说明](https://github.com/PengyuLaider/WUT-Link/releases/tag/v2.2.0) · [校验文件](#verify) · [分享给同学](#share)

<a id="windows"></a>
## Windows 3.0.0

<p align="center"><img src="images/setup.png" width="470" alt="安装向导，默认仅安装到当前用户"></p>

1. 完整解压 [安装包](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0-Setup.zip)，保留同目录下的 EXE 和 MSI。
2. 运行 `WUT-Link-Setup.exe`。个人电脑可选“仅为当前用户安装”。整机安装需要管理员确认，各用户的凭据独立保存。
3. 从开始菜单打开 **WUT Link 校园网助手**，按[五页导览](../Desktop/README.md)完成配置。

**从旧版升级**时先停止本次监控并关闭旧窗口，使用原来的安装范围。升级后检查校园账号、备用网络、登录自启及 UU 选项，点击“保存并启动”。只有远程访问途径时，建议等到有人能现场处理再升级。

Windows 使用系统 PowerShell 5.1、.NET Framework 4.8 和系统 curl。自动认证需要 Microsoft Edge。程序未使用发布者证书签名，遇到安全软件告警请[保留检测信息](faq.md#install)。

<a id="mac"></a>
## macOS 2.2.0

先在“关于本机”查看芯片类型，下载 [Apple 芯片](https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/WUT-Link-2.2.0-macOS-arm64.zip) 或 [Intel 版本](https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/WUT-Link-2.2.0-macOS-x86_64.zip)。解压后将 `WUT Link.app` 移至“应用程序”。建议 macOS 14 或更新版本。

首次使用请在现场处理定位和钥匙串授权。自动认证需要已安装的 Chrome、Edge 或 Chromium。应用未经过 Apple 公证。[Mac 使用与卸载说明](../portable/README.md#mac)

<a id="linux"></a>
## Linux 2.2.0

在下载目录执行下列命令。Debian 12 或 Ubuntu 22.04 及以上优先选 [DEB](https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/wut-link_2.2.0_all.deb)。

~~~sh
sudo apt install ./wut-link_2.2.0_all.deb
wut-link
~~~

其他发行版可选[通用包](https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/WUT-Link-2.2.0-Linux.tar.gz)，依赖和终端配置请看 [Linux 手册](../portable/README.md#linux)。

~~~sh
tar -xzf WUT-Link-2.2.0-Linux.tar.gz
cd WUT-Link-2.2.0-Linux
python3 wut_link.py
~~~

没有图形桌面时，请直接看[命令行配置](../portable/README.md#server)。有线主机不适用 Wi-Fi 切换功能。

<a id="verify"></a>
## 核对下载文件

按系统选择校验清单，核对与你下载的**同名文件**对应的 64 位十六进制值。若不一致，请先停止安装。

- [Windows 3.0.0 的 SHA-256](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/SHA256SUMS.txt)
- [macOS 与 Linux 2.2.0 的 SHA-256](https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/SHA256SUMS.txt)

在下载目录运行与你的系统相符的命令。

~~~powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\WUT-Link-3.0.0-Setup.zip
~~~

~~~sh
# macOS，Intel 用户把 arm64 换成 x86_64
shasum -a 256 WUT-Link-2.2.0-macOS-arm64.zip

# Linux，使用通用包时换成对应文件名
sha256sum wut-link_2.2.0_all.deb
~~~

<a id="share"></a>
## 安装到另一台电脑

直接分享本页或完整 ZIP。不要复制应用数据目录、系统钥匙串、门户链接或运行日志。Windows 的“设置 → 导出配置”可以单独分享网络规则，默认省略私人 Wi-Fi 名称。接收者需要填入自己的校园账号，并决定是否启用 UU 自动恢复。

[Windows 配置](../Desktop/README.md) · [Mac 与 Linux 配置](../portable/README.md) · [检查远程路径](remote.md)
