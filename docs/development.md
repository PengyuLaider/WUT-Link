<p align="center">
  <a href="../README.md"><img src="images/wut-link.svg" width="46" height="46" alt="WUT Link"></a><br>
  <a href="../README.md"><b>WUT Link</b></a>　|　<a href="README.md">手册</a> · <a href="download.md">下载</a> · <a href="../Desktop/README.md">Windows</a> · <a href="../portable/README.md">Mac 与 Linux</a> · <a href="remote.md">远程工位</a> · <a href="faq.md">排查</a> · <a href="privacy.md">隐私</a> · <b>开发</b> · <a href="../CHANGELOG.md">更新</a>
</p>

# 构建与验证

| 目录 | 用途 |
| --- | --- |
| [Desktop](../Desktop) | Windows 界面、网卡速率、后台控制、UU 进程检查及安装器 |
| [Watch-Wifi.ps1](../Watch-Wifi.ps1) · [WlanClient.cs](../WlanClient.cs) | Windows 恢复策略与无线网卡查询 |
| [Whut-Portal.ps1](../Whut-Portal.ps1) | 武理门户识别、登录与复查 |
| [portable](../portable) | Mac 与 Linux 的网络适配、恢复策略、流量显示、UU 检查、桌面与命令行 |
| [tests](../tests) | 模拟网卡、虚拟时钟、门户表单、进程恢复与安装测试 |

## Windows

需要 .NET Framework 4.8、Windows PowerShell 5.1、带 `msilib` 的 Python 3.9–3.12、Pillow 和 Node.js。以下命令均从仓库根目录执行。

~~~powershell
python -m pip install Pillow
python -B .\Desktop\build_installer.py
~~~

产物是 `WUT-Link-3.0.0.msi` 和 `WUT-Link-3.0.0-Setup.zip`。每次打包会生成新的安装元数据。测试安装器时提供一个新的临时目录。

~~~powershell
$check = Join-Path $env:TEMP ('WutLink-Audit-' + [guid]::NewGuid().ToString('N'))
powershell.exe -NoProfile -STA -File .\tests\Test-Setup.ps1 -AuditDir $check
powershell.exe -NoProfile -File .\tests\Test-Recovery.ps1
powershell.exe -NoProfile -File .\tests\Test-PortalTransport.ps1
node tests/Test-PortalDom.js
~~~

安装器测试检查配套文件的 SHA-256、安装范围、目录和自启入口。不会执行安装事务。网络场景测试使用虚拟网卡，传输测试只使用本地模拟服务。

**在测试环境安装后**，把 `$app` 指向包含 `WutLink.exe` 与 `Wut.Wlan.dll` 的目录。下方示例使用当前用户安装目录。

~~~powershell
$app = Join-Path $env:LOCALAPPDATA 'Programs\WUT Link'
$shots = Join-Path $env:TEMP ('WutLink-Preview-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $shots
powershell.exe -NoProfile -STA -File .\tests\Test-Desktop.ps1 -InstallDir $app -PreviewDirectory $shots
powershell.exe -NoProfile -STA -File .\tests\Test-ProfileApply.ps1 -InstallDir $app
powershell.exe -NoProfile -File .\tests\Test-UuRemote.ps1 -InstallDir $app
~~~

桌面测试用合成数据离屏渲染所有页面。配置测试使用隔离目录，保存虚拟凭据并启动观察进程。UU 测试的启动与退出行为使用模拟进程。

两项可选检查需使用实机环境。`Test-Throughput.ps1 -InstallDir $app` 会读取当前连接的无线网卡与收发字节计数。`Test-UuRemote.ps1 -InstallDir $app -CheckInstalledClient` 会核对已安装的网易客户端。两项检查都不主动换网或关闭 UU。

## Linux 与 macOS

~~~sh
python3 -B -m unittest discover -s tests -p 'test_*.py'
node tests/portal-form.js
~~~

[平台构建命令](../portable/README.md#build) · [自动构建](https://github.com/PengyuLaider/WUT-Link/actions/workflows/desktop.yml) · [工作流文件](../.github/workflows/desktop.yml)

工作流在 Ubuntu 虚拟显示器中运行 [界面测试](../tests/preview_portable.py)，直接加载 DEB 中的代码。UI 使用模拟配置和流量。无桌面模式使用标准库，桌面渲染另需 Tk 与 Pillow。macOS 应用打包后执行 `--self-test`，检查系统框架、钥匙串后端及流量依赖是否可加载。

## 验证范围

| 版本 | 已检查 | 尚需现场验证 |
| --- | --- | --- |
| Windows 3.0.0 | 19 个恢复场景、表单拒绝条件、回环传输、五页离屏渲染、配置持久化、UU 重试限制、Windows 10 当前用户升级与网卡采样 | 真实校园账号掉线登录、跨网络远程重连、真实退出 UU 后重开、整机 UAC 安装 |
| Mac 与 Linux 3.0.0 | [三种环境的构建记录](https://github.com/PengyuLaider/WUT-Link/actions/runs/52448236961)，每种运行 30 项测试与模拟表单检查。Mac 校验临时签名与依赖，Linux 检查两种包、五页交互、深浅色与紧凑布局 | 校园网认证、网卡权限、实际换网和 UU 客户端重启，Mac 实机显示与授权 |

请优先提交单独、可重复的改动。新增截图只用演示数据。修改恢复逻辑时补充正常联网、超时、重复失败与禁止换网场景。

[查看更新记录](../CHANGELOG.md) · [提交反馈前请先脱敏](privacy.md#report)
