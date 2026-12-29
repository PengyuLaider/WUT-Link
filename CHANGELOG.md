<p align="center">
  <a href="README.md"><img src="docs/images/wut-link.svg" width="46" height="46" alt="WUT Link"></a><br>
  <a href="README.md"><b>WUT Link</b></a>　|　<a href="docs/README.md">手册</a> · <a href="docs/download.md">下载</a> · <a href="Desktop/README.md">Windows</a> · <a href="portable/README.md">Mac 与 Linux</a> · <a href="docs/remote.md">远程工位</a> · <a href="docs/faq.md">排查</a> · <a href="docs/privacy.md">隐私</a> · <a href="docs/development.md">开发</a> · <b>更新</b>
</p>

# 版本记录

[下载中心](docs/download.md) · [GitHub Releases](https://github.com/PengyuLaider/WUT-Link/releases) · [完整提交记录](https://github.com/PengyuLaider/WUT-Link/commits/main/)

## 3.0.0　Windows、macOS 与 Linux

[安装向导](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0-Setup.zip) · [独立 MSI](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0.msi) · [SHA-256](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/SHA256SUMS.txt) · [变更对比](https://github.com/PengyuLaider/WUT-Link/compare/v2.2.0...v3.0.0)

[Apple 芯片](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0-macOS-arm64.zip) · [Intel Mac](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0-macOS-x86_64.zip) · [Debian / Ubuntu](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/wut-link_3.0.0_all.deb) · [Linux 通用包](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0-Linux.tar.gz)

原 3.0.0 发行页补齐了四个 Mac 和 Linux 包。Windows ZIP 与 MSI 保留[首发提交](https://github.com/PengyuLaider/WUT-Link/commit/5444732b7bbd1c4809c04f65b6be468229e08ffc)的文件，校验清单扩展到六个包。3.0.0 标签同步到含三端代码和说明的提交。

[![Windows 3.0.0 深色概览，演示数据](docs/images/overview-dark.png)](Desktop/README.md)

- **五个页面重新设计。** 可折叠导航、深浅色和跟随系统、应用内玻璃效果、通透度调节与窄屏重排。
- **实时网卡曲线。** 约每两秒更新上传和下载读数，保留最近 30 个样本与峰值。切换 Wi-Fi 后清空旧曲线。
- **概览快捷控制。** 可直接启动、停止监控，编辑观察或恢复模式、校园认证和 UU 自启。保存后生效。
- **UU 远程恢复。** 识别受支持的安装，连续两次确认退出才尝试启动。支持暂停一小时和重试限制。Windows 与 Mac 检查签名，Linux 限可识别的系统级原生桌面安装。新安装默认关闭。
- **安装与分享。** Windows 向导保留当前用户与整机安装两种范围。网络规则与凭据独立，导出不携带 UU 设置或路径。

[![Linux 3.0.0 概览，虚拟桌面演示数据](docs/images/linux-overview.png)](docs/README.md#portable)

Mac 与 Linux 新增按信号优先、尝试其他已保存网络、网络规则导入导出，保留登录自启选项。Linux 继续支持不安装图形组件的[前台监控](portable/README.md#server)。

升级前请停止监控，Windows 保留原安装范围。校园网与备用网络设置可沿用。若需要回退，请提前保留旧安装包和导出的网络规则，停止监控并卸载新版后再装旧版。回退后重新检查凭据与自启，2.2.0 不含 UU 恢复。

## 2.2.0　Windows、macOS 与 Linux

[历史发行版](https://github.com/PengyuLaider/WUT-Link/releases/tag/v2.2.0) · [SHA-256](https://github.com/PengyuLaider/WUT-Link/releases/download/v2.2.0/SHA256SUMS.txt) · [macOS 与 Linux 使用手册](portable/README.md)

增加 Mac 桌面、Linux 桌面和终端入口，提供校园网认证、已保存备用 Wi-Fi 切换、只观察和用户登录自启。当前 Mac 与 Linux 的稳定下载仍为此版本。

[返回项目首页](README.md)
