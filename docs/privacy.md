<p align="center">
  <a href="../README.md"><img src="images/wut-link.svg" width="46" height="46" alt="WUT Link"></a><br>
  <a href="../README.md"><b>WUT Link</b></a>　|　<a href="README.md">手册</a> · <a href="download.md">下载</a> · <a href="../Desktop/README.md">Windows</a> · <a href="../portable/README.md">Mac 与 Linux</a> · <a href="remote.md">远程工位</a> · <a href="faq.md">排查</a> · <b>隐私</b> · <a href="development.md">开发</a> · <a href="../CHANGELOG.md">更新</a>
</p>

# 数据、权限与分享

在受信任的校园 Wi-Fi 上配置本人的账号。武理认证门户可能采用 HTTP。网络名称与地址相同并不能独立证明接入点可信。请勿在陌生热点上开启自动认证。

## 本机保存哪些数据

| 内容 | Windows | macOS | Linux |
| --- | --- | --- | --- |
| 校园账号和密码 | 当前用户的 DPAPI | 用户钥匙串 | Secret Service，或以 `--ask` 从终端临时输入 |
| 规则与状态 | `%LOCALAPPDATA%\WutLink` | `~/Library/Application Support/WUT Link` | 默认 `~/.config/wut-link`，遵循 XDG 配置目录 |
| 私人 Wi-Fi 密码 | 由系统管理 | 由系统管理 | 由 NetworkManager 管理 |
| UU 远程 | 恢复偏好、启动器路径、运行状态 | 恢复偏好、暂停时间与进程状态 | 恢复偏好、暂停时间与进程状态 |

同一台电脑上的各个用户需要分别配置。不要共享个人数据目录、原始状态文件、系统凭据或未脱敏的日志。

## 会发生哪些网络访问

- 助手通过系统接口读取 Wi-Fi。联网检查会访问 Microsoft Connect Test、百度等探测地址，发现门户时还可能访问 `1.1.1.1`。
- 启用自动认证后，只在指定校园 Wi-Fi、门户地址和登录表单符合要求时填写本人的凭据。真实登录由学校门户处理。遇到验证码需要手动完成。
- 桌面版首页的速度计读取本机无线网卡计数，不额外下载测速文件。玻璃卡片只绘制应用背景。
- 单独启用后，桌面版可在本机检查并启动符合[识别条件](../portable/README.md#uu)的 UU 远程。助手不收集 UU 密码或修改访问权限。请单独核对 UU 的账号和授权。
- 正常运行不会把本机设置或运行日志上传到 GitHub。

## 如何迁移与清理

桌面版的“设置 → 导出配置”只导出网络规则，默认不含备用 Wi-Fi 名称。即使主动包含这些名称，校园凭据、私人 Wi-Fi 密码、UU 路径和 UU 恢复开关也不会随配置导出。接收者需在自己的系统里保存网络并单独配置账号。

Windows 卸载时保留个人设置。若要删除本机凭据及监控记录，先通过“设置 → 清除本机配置”操作。Mac 和 Linux 先取消自启并保存，使用“删除凭据”停止监控并移除钥匙串中的账号。需要清除其余规则和状态时，退出窗口并确认监控已停止，再删除上表中的应用数据目录。

<a id="report"></a>
## 公开反馈前

- 用 `Home-5G` 等虚构名称代替私人 Wi-Fi。遮挡姓名、学号、账号、密码、设备标识、IP、路径与二维码。
- 请勿上传认证跳转链接、浏览器调试文件、完整日志或账号截图。登录链接可能携带当前会话参数。
- 建议提供系统、应用版本、是否开启自动恢复、校园或备用网络、显示的状态及可复现步骤。
- 若涉及可被利用的安全问题，请避免在公开 Issue 中披露敏感技术细节或凭据。

[常见问题](faq.md) · [提交已脱敏的反馈](https://github.com/PengyuLaider/WUT-Link/issues/new/choose)
