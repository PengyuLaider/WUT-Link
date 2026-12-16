<p align="center">
  <a href="https://pengyulaider.github.io/WUT-Link/"><img src="docs/images/cover.png" alt="WUT Link · 武理校园网助手" width="100%"></a>
</p>

<p align="center">
  <strong><a href="https://github.com/PengyuLaider/WUT-Link/releases/download/v2.1.0/WUT-Link-2.1.0-Setup.zip">下载 Windows 安装包 · v2.1.0</a></strong>
  &nbsp; · &nbsp; <a href="https://pengyulaider.github.io/WUT-Link/">交互式界面导览</a>
  &nbsp; · &nbsp; <a href="https://github.com/PengyuLaider/WUT-Link/releases/tag/v2.1.0">发布说明与校验文件</a>
</p>

**WUT Link** 是为武汉理工大学 `WHUT-WLAN` 开发的 Windows 校园网助手。连接校园 Wi-Fi 后，助手可以自动填写并提交武理门户的认证表单。如果等待超时仍无法上网，它会尝试你指定的备用 Wi-Fi。

<table>
  <tr>
    <td width="50%"><a href="docs/images/overview.png"><img src="docs/images/overview.png" alt="浅色界面，WHUT-WLAN 属于校园内网，当前可以上网"></a></td>
    <td width="50%"><a href="docs/images/external.png"><img src="docs/images/external.png" alt="深色界面，示例私人 Wi-Fi 属于外网，也可作为工作网络"></a></td>
  </tr>
  <tr>
    <td align="center"><b>校园内网</b> · 等待认证时仍属于内网</td>
    <td align="center"><b>外网</b> · 可把私人 Wi-Fi 加入工作网络</td>
  </tr>
</table>

## 第一次使用

1. **安装。** 完整解压上方的安装包，运行 `WUT-Link-Setup.exe`。个人电脑选择“仅为当前用户安装”，整机安装会请求管理员授权。
2. **填写自己的账号。** 在 Windows 中连接一次 `WHUT-WLAN`，打开 WUT Link，在“校园网认证”填写本人的校园网账号和密码。校园网名称已预填。
3. **选择备用 Wi-Fi。** 先让 Windows 保存私人 Wi-Fi，再在助手中选择附近已保存的网络，或输入完整名称后点击“添加”。可以按列表排序，也可以让信号强的频段优先。
4. **保存并启动。** 在“设置”确认登录自启和自动恢复选项。点击“保存并启动”后即可关闭窗口。开会、下载或训练模型时，可取消“允许自动认证和切换网络”，保存后进入只观察模式。

<details>
<summary><strong>查看校园网认证、备用 Wi-Fi 与设置界面</strong></summary>

| 校园网认证 | 自定义备用 Wi-Fi |
| --- | --- |
| ![空白账号与密码输入框](docs/images/campus.png) | ![备用网络排序和信号优先选项](docs/images/backup.png) |

![浅色、深色、跟随系统、登录自启和配置导出](docs/images/settings.png)

截图来自桌面程序的演示数据。`Home-5G` 和 `Home-2G` 是示例名称，新用户的备用列表为空。

</details>

## 什么时候会切换

| 当前情况 | 助手的处理 |
| --- | --- |
| 校园 Wi-Fi 需要认证 | 连续三轮检测失败后查找当前门户，提交登录后复查互联网连接。默认等待 120 秒，可设为 30–300 秒。 |
| 认证超时 | 按用户设置尝试可见、已保存的备用 Wi-Fi。列表以外的网络需要单独勾选。 |
| 已验证可用的 Wi-Fi 断开 | 先给 Windows 约 6 秒重连。备用连接失效时优先尝试校园网。整轮失败后等待 90 秒再试。 |
| 手动连上其他 Wi-Fi | 等待工作网络出现。只观察模式会停用自动认证和切换。 |

## 账号与分享

- 登录信息由 Windows 按当前用户加密保存在本机。自动认证会把账号和密码提交给武理门户。门户可能使用 HTTP，请在可信的校园 Wi-Fi 上使用。需要验证码时，请通过 Windows 的 Wi-Fi 通知完成认证。
- **分享给同学只需发送安装 ZIP。** 对方在自己的电脑上填写账号和密码。导出的 JSON 仅含规则，默认省略备用 Wi-Fi 名称，迁移时可以选择一并导出。
- 更新可保留已有用户设置。卸载前需要删除本机数据时，先在“设置”点击“清除本机配置”。提交问题时请遮住账号、个人 Wi-Fi 名称、IP 地址和认证网址中的参数。

## 运行与构建

适用于带无线网卡的 Windows 10 / 11 桌面系统，需要 Windows PowerShell 5.1、.NET Framework 4.8、系统 `curl.exe` 和 Microsoft Edge。若 Windows 拒绝读取 Wi-Fi，请检查位置服务以及桌面应用的位置权限。

<details>
<summary><strong>从源码构建及运行隔离测试</strong></summary>

使用带 `msilib` 的 Windows Python 3.9–3.12、Pillow、系统 .NET Framework C# 编译器和 Node.js。以下命令在仓库根目录执行。构建产物为版本化的 MSI 和含安装启动器的 ZIP。

~~~powershell
python -m pip install Pillow
python -B .\Desktop\build_installer.py
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File .\tests\Test-Recovery.ps1
node .\tests\Test-PortalDom.js
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File .\tests\Test-PortalTransport.ps1
~~~

恢复测试使用虚拟无线网卡和时钟。门户测试使用模拟表单与本机回环服务。桌面程序的离屏检查可对已安装的程序目录运行。

~~~powershell
powershell.exe -NoProfile -STA -NonInteractive -ExecutionPolicy RemoteSigned -File .\tests\Test-Desktop.ps1 -InstallDir "$env:LOCALAPPDATA\Programs\WUT Link"
~~~

</details>

个人维护的社区项目。欢迎通过 [Issues](https://github.com/PengyuLaider/WUT-Link/issues) 反馈 Windows 版本、助手版本及复现步骤。
