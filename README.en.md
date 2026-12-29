<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/masthead-dark.svg">
  <img src="docs/images/masthead.svg" width="100%" alt="WUT Link · 武理校园网助手">
</picture>
<p align="center"><a href="README.md">简体中文</a> · <b>English</b>　|　<a href="#packages">Download</a> · <a href="#setup">Set up</a> · <a href="CHANGELOG.md">Changelog</a> · <a href="https://github.com/PengyuLaider/WUT-Link/issues/new/choose">Issues</a></p>

# WUT Link

A community tool for Wuhan University of Technology Wi-Fi. Install it on the **workstation you need to reach**. If the workstation stays connected to `WHUT-WLAN` but loses Internet access, WUT Link can try signing in to the campus portal again. You decide whether it should stay on campus Wi-Fi or try a saved backup network.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/overview-dark.png">
    <img width="95%" src="docs/images/overview.png" alt="Windows 3.0.0 dashboard with sample data">
  </picture>
</p>

<p align="center"><sub>Windows dashboard with sample data · <a href="docs/images/overview.png">Light</a> · <a href="docs/images/overview-dark.png">Dark</a> · <a href="Desktop/README.md">Interface guide in Chinese</a></sub></p>

<a id="packages"></a>
## Downloads

| Platform | Packages | What you need |
| --- | --- | --- |
| Windows 10 / 11 · 3.0.0 | [Setup ZIP](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0-Setup.zip) · [MSI](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0.msi) | Edge for portal sign-in |
| macOS · 3.0.0 | [Apple silicon](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0-macOS-arm64.zip) · [Intel](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0-macOS-x86_64.zip) | Location and Keychain access |
| Linux · 3.0.0 | [Debian / Ubuntu](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/wut-link_3.0.0_all.deb) · [tar.gz](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/WUT-Link-3.0.0-Linux.tar.gz) | NetworkManager, nmcli, curl, Python 3.10+ |

Use the [SHA-256 manifest for all six downloads](https://github.com/PengyuLaider/WUT-Link/releases/download/v3.0.0/SHA256SUMS.txt). The Windows installer is unsigned and the Mac app is not notarized. On macOS and Linux, install Chrome, Edge or Chromium for portal sign-in. The user interface is in Chinese.

<a id="setup"></a>
## Set up the host

1. Save the campus and backup Wi-Fi networks in the operating system first. On Windows, extract the whole ZIP and run `WUT-Link-Setup.exe`.
2. In **校园网认证**, enter your own campus credentials. Only enable sign-in on trusted campus Wi-Fi. The university portal may use HTTP. Captchas and account limits require manual action.
3. For SSH over a campus VPN, leave the backup list empty and disable other saved networks. For a remote client that works across networks, add verified backups in **备用 Wi-Fi**.
4. Use **只观察** to observe without signing in or switching networks. Choose **自动恢复** to enable recovery, then **保存并启动** to apply your changes.
5. On supported desktop installations, **UU 远程** can restart the installed NetEase UU Remote client after it exits. This is opt-in and independent of network recovery. Pause before quitting the client intentionally. WUT Link does not configure remote access permissions. The Mac client checks `/Applications/UURemote.app`. Linux detection is limited to recognized system-wide native desktop packages, with no support for Wine or headless sessions.

The host must stay awake and the monitor must already be running. Internet reachability does not guarantee SSH or desktop access. A switch may change the host address. Test from another device while you still have local access.

### Mac and Linux desktop

[![Linux overview in dark mode using simulated data](docs/images/linux-overview-dark.png)](docs/README.md#portable)

Both use the same five pages for live interface rates, campus sign-in, saved Wi-Fi priorities, optional UU recovery and settings. The [gallery](docs/README.md#portable) shows the Linux package in a test environment. Linux desktops need Tk, Pillow and ImageTk. Stop the old monitor before upgrading. You can export network rules without credentials. Private Wi-Fi names are omitted by default.

### Headless Linux

On a Wi-Fi host with NetworkManager, use an interactive terminal. Run `wut-link --configure`, then `wut-link --foreground --ask` if there is no unlocked Secret Service. Do not include passwords in command arguments. Keep the process alive independently of the SSH session.

## Privacy and support

Each installation starts without personal credentials or private SSIDs. Windows uses per-user DPAPI, macOS uses Keychain, and Linux can use Secret Service or temporary terminal input. Do not post login URLs, raw logs, personal network names, IP addresses or secrets in issues.

[Build and test](docs/development.md) · [Release notes](https://github.com/PengyuLaider/WUT-Link/releases/tag/v3.0.0) · [Report an issue](https://github.com/PengyuLaider/WUT-Link/issues/new/choose)

WUT Link is an independent community project and is not affiliated with the university.
