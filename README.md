# Xbox 下载助手 · 手机一键开关

给 [Zachery-Liu/luci-app-xboxdownload-openwrt](https://github.com/Zachery-Liu/luci-app-xboxdownload-openwrt) 做的轻量手机控制层：在 iPhone / 安卓浏览器里一键开启或关闭 Xbox 下载助手。

它不是下载加速器本体，也不修改现成插件代码；只是在本机 LAN 提供一个独立页面和 CGI，直接调用已安装的 `xboxdownload_openwrt` 服务。

## 功能

- 手机网页大按钮：一键开启 / 一键关闭；
- 手机页新增「设备加速」开关列表，可逐台暂停／继续加速，对应 LuCI「Xbox 下载助手 → 设备」里的同名开关；
- 独立访问密钥，随机生成、可自行修改；
- 默认只监听路由器 LAN IP 的 `18081` 端口，不复用 LuCI、dnsmasq、雷神或 Xbox 下载助手的监听端口；
- 支持 iPhone「添加到主屏幕」，180×180 图标沿用最早版本的 X 大小比例，蓝绿色渐变底色铺满，X 为白色；
- 页面左上角恢复最早版本的 38×38 圆角蓝绿色渐变 X 标记，只把 X 由黑色改成白色；
- 支持 iPhone 快捷指令：点桌面图标直接切换开关，不打开 LuCI；
- 关闭时不仅停止服务，还会把现成插件的 `enabled` 设为 `0`，重启路由器后不会自动启动去和 PassWall、雷神 TUN 抢规则；
- 由助手验证服务状态，应用失败时由助手回滚；
- 安装和升级保留助手当前的启用状态和设备配置；
- 提供 JSON 接口，可给 iOS 快捷指令或其他自动化调用。

## 前提

1. 路由器是 OpenWrt、ImmortalWrt 或 iStoreOS，按固件的包管理器选择 APK 或 IPK；
2. 已安装现成 Xbox 下载助手：
   - `luci-app-xboxdownload-openwrt`（主包）
   - 逐台开关需要主插件提供 `set_device_paused`。可用 `ubus -v list xboxdownload_openwrt` 检查。旧版只支持总开关。
3. 路由器能执行 `flock`。OpenWrt 25.12 的 BusyBox 已提供该命令；
4. 建议先在 LuCI → 服务 → Xbox 下载助手 里添加 Xbox 固定 IP/MAC、保存并应用，确认现成插件本身能启动。

## 安装

将对应安装包上传到路由器的 `/tmp/`。使用 APK 的 OpenWrt 或 ImmortalWrt 如缺少 `curl`，先执行 `apk update && apk add curl`。

### 使用 apk 的固件

本地构建和 GitHub Actions 生成的 APK 未签名。核对来源和 SHA256 后，使用以下命令安装本地包。

```sh
apk add --allow-untrusted /tmp/xboxdownload-switch-1.0.0-r2026122801.apk
```

### 使用 opkg 的固件

```sh
opkg install /tmp/xboxdownload-switch_1.0.0-2026122801_all.ipk
```

也可以直接把 IPK 放到 iStoreOS 网页手动安装。

> iStore 的“已安装/应用列表”只读取带 iStore 元数据的商店应用。本包是独立离线包，也没有注册 LuCI 菜单，所以不会出现在 iStore 应用列表或 LuCI“服务”菜单里，这不是安装失败。是否装上以 `opkg list-installed | grep xboxdownload-switch` 为准。若路由器上已装过同一版本，再次离线安装不会新增安装记录。

两种安装包都会执行以下操作。

- 首次生成 32 位随机访问密钥并保存到 `/etc/xboxswitch.key`（权限 600）；
- 新建独立 uhttpd 实例 `uhttpd.xboxswitch`；
- 把管理页面和主屏幕图标 `apple-touch-icon.png` 装到 `/www-xbox-switch/`；
- 重启 uhttpd 使配置生效。

不会修改现成 Xbox 下载助手的程序文件，也不会修改雷神或 PassWall 配置。

## 获取访问地址和密钥

安装日志会输出访问地址。通过 SSH 查看地址和密钥：

```sh
# 手机控制页的监听地址，通常是 路由器LAN_IP:18081
uci -q get uhttpd.xboxswitch.listen_http

# 查看访问密钥
cat /etc/xboxswitch.key
```

例如监听地址是 `192.168.x.x:18081`，手机浏览器就打开：

```text
http://192.168.x.x:18081/
```

## 修改 / 重置访问密钥

密钥在路由器本地，随时可改。建议只用大小写字母、数字、下划线，长度 16～64 位，不要有空格或中文。

例如改成 `MyXboxSwitch_2026_example`（换成自己的，不要照抄）：

```sh
printf '%s\n' 'MyXboxSwitch_2026_example' > /etc/xboxswitch.key
chmod 600 /etc/xboxswitch.key
sync
cat /etc/xboxswitch.key
```

立即生效，不需要重启服务或路由器。修改后：

- 手机/电脑网页已保存的旧密钥会失效：页面底部点“更换密钥”，或等提示密钥失效后重新输入；
- iPhone 快捷指令里的 `Authorization` 请求头也要同步改成新密钥；
- 旧密钥立即不可用。

## iPhone 使用

### 方式一：Safari 桌面图标

1. iPhone 连接与路由器相同的 Wi-Fi；
2. Safari 打开 `http://路由器LAN_IP:18081/`；
3. 输入访问密钥，点“连接”（只需输入一次，保存在该浏览器本地）；
4. 点中间大圆按钮：
   - 灰色“已停止” → 点“一键开启”；
   - 绿色“运行中” → 点“一键关闭”；
   - 黄/橙色“启动中…” → 表示 `enabled=1` 但服务尚未就绪，点按钮可停用并清除自启；
5. Safari 分享 → 添加到主屏幕，桌面图标是蓝绿色渐变铺满底、白色 X、原始比例大小，以后从桌面图标进入。

> 从旧版本升级后，iOS 可能还缓存着旧图标（之前的网页截图）：先在桌面删除旧图标，再重新“添加到主屏幕”。如果用的是快捷指令图标，那个图标由快捷指令自己的设置决定，需要在快捷指令里单独更换。

网页方式是“打开桌面图标 → 点一次大按钮”。

### 方式二：快捷指令，真·一下直接切换

1. 打开 iPhone「快捷指令」，新建快捷指令；
2. 添加操作「获取 URL 内容」；
3. URL 填：

   ```text
   http://路由器LAN_IP:18081/cgi-bin/xboxdl?action=toggle
   ```

4. 方法用 `POST`，在「请求头」中添加 `Authorization`，值填 `Bearer 你的访问密钥`，Bearer 后留一个空格；
5. 可选：添加「显示通知」，内容选上一步的结果；
6. 命名为 `Xbox开关`，分享 → 添加到主屏幕。

点一下桌面图标就会切换：运行中或已启用就停止并禁用自启；已停止就启用并启动。

- 第一次运行 iOS 可能询问是否允许访问本地网络，请选择允许；
- 密钥保存在该快捷指令的请求头中，不要把这个快捷指令分享给别人；
- 改了访问密钥后要同步修改快捷指令请求头。

## 安卓桌面快捷方式

1. 在 [HTTP Shortcuts](https://github.com/Waboodoo/HTTP-Shortcuts) 中导入 [xbox-shortcuts.json](android/xbox-shortcuts.json)，选择「合并」保留已有快捷方式。
2. 打开全局变量，将 `xbox_router_ip` 设为路由器的局域网 IPv4 地址，默认是 `192.168.1.1`。只填 IP。
3. 将 `xbox_switch_key` 设为路由器上 `/etc/xboxswitch.key` 的内容。只填密钥，快捷方式会自动加上 `Bearer`。
4. 在「Xbox 下载助手」分类里，把「开启 Xbox 加速」和「关闭 Xbox 加速」分别添加到主屏幕。

两条快捷方式分别发送 POST 请求，重复点击同一个图标仍执行同一操作。密钥只在手机上填写，模板中留空。

## 设备加速（逐台开关）

手机页大按钮下方会列出你在现成插件「服务 → Xbox 下载助手 → 设备」里已添加的设备。设备名从路由器 DHCP 租约读取，读不到名字时直接显示 IP。

- 开关**开启**：允许这台设备加速（把 IP 从 `xboxdownload_openwrt.main.paused_devices` 移除）；
- 开关**关闭**：暂停这台设备的加速（把 IP 写入 `paused_devices`）；
- 总开关 `enabled=1` 时切换会立即让 `xboxdownload_openwrt` 重启应用，通常几秒内生效；
- 总开关关闭时，设备开关只保存设置，并提示“总开关开启后生效”；
- 全部设备都暂停时服务本来就不会运行，页面会显示「全部设备已暂停」，不会误显示成启动中；点上方大按钮可关闭总开关，或在下方打开至少一台设备；
- 只改设备暂停列表，不会改节点、线路、设备 IP/MAC 或其他设置。

官方版本设备列表里的「暂停加速／继续加速」正是通过这个 `paused_devices` 列表工作，因此手机页和 LuCI 是同一套设置；刷新 LuCI 后状态也会一致。

## 状态含义

| state | running | enabled | 含义 |
|---|---:|---:|---|
| `running` | true | true | 现成插件已就绪，DNS/HTTP302 规则已挂载 |
| `starting` | false | true | `enabled=1`，但服务还没就绪（可能正在启动或配置不完整） |
| `stopped` | false | false | 已停止且禁用自启 |
| `unavailable` | - | - | 未检测到现成 Xbox 下载助手插件 |

状态来自助手的 `status`。所有设备暂停时为 `all_paused`，DNS 暂停时为 `dns_paused`，启动失败时为 `failed`。

## 开启 / 关闭到底做了什么

总开关通过 `configure` 提交 `enabled` 和 `background=1`，逐台操作通过 `set_device_paused` 提交 IP 和暂停标记。面板使用 `configure_status` 等待后台任务完成，再读回状态。即使 DNS 探测暂停了接管，关闭操作也会请求助手停止服务。

## 和 PassWall、雷神一起用

本工具是手动开关，**不会自动检测或控制** PassWall、雷神加速器。

推荐顺序：

- **下载游戏**：先关闭雷神 TUN 和 PassWall → 手机点“一键开启”；
- **联机游戏 / 开梯子**：先在手机点“一键关闭” → 再打开雷神或 PassWall。

如果 LuCI 里一直显示“服务正在启动”：

1. 先到配套手机页面点“一键关闭”，清理残留的 `enabled`；
2. 到现成插件 LuCI 页面确认 Xbox 固定 IP/MAC 已保存、模式和后端配置正确；
3. 关闭雷神与 PassWall 后，再从手机点“一键开启”。

## HTTP 接口

```text
GET       /cgi-bin/xboxdl?action=status
POST      /cgi-bin/xboxdl?action=toggle
POST      /cgi-bin/xboxdl?action=start
POST      /cgi-bin/xboxdl?action=stop
POST      /cgi-bin/xboxdl?action=restart
POST      /cgi-bin/xboxdl?action=device&ip=192.168.60.60&enable=0
```

`action=device` 时 `enable=0` 表示暂停该设备加速，`enable=1` 表示继续／允许加速。IP 必须已在现成插件的设备列表中。

所有请求均须携带 `Authorization: Bearer 你的访问密钥`。返回 JSON，例如：

```json
{"ok":true,"running":true,"enabled":true,"state":"running","service":"xboxdownload_openwrt","client":"192.168.60.60","paused_devices":"","devices":[{"ip":"192.168.60.60","name":"Xbox","paused":false}]}
{"ok":true,"running":false,"enabled":false,"state":"stopped","service":"xboxdownload_openwrt","client":"192.168.60.60","paused_devices":"","devices":[{"ip":"192.168.60.60","name":"Xbox","paused":false}]}
{"ok":true,"running":false,"enabled":true,"state":"all_paused","service":"xboxdownload_openwrt","client":"192.168.60.60","paused_devices":"192.168.60.60","devices":[{"ip":"192.168.60.60","name":"Xbox","paused":true}]}
```

- GET 仅用于读取状态。旧版带 `key=` 的地址需要更新，建议轮换曾放在网址里的密钥。
- 200 表示操作成功，401 表示密钥错误，409 表示助手忙或状态已变化，503 表示接口不可用或结果待确认。

## 安全说明

- 只绑定安装时检测到的路由器 LAN IPv4 地址，不监听 WAN；不要把 `18081` 映射到公网；
- 密钥文件权限 `600`，页面不回显密钥；
- 这是局域网 HTTP 控制页，不是 HTTPS，也不要在公共 Wi-Fi 暴露；
- 不要在公开 Issues/截图里泄露你的访问密钥、Xbox 公网信息或路由器管理密码。

## 卸载

使用 `apk` 的固件执行 `apk del xboxdownload-switch`。使用 `opkg` 的固件执行以下命令。

```sh
opkg remove xboxdownload-switch
```

只卸载手机控制页、CGI、独立 `uhttpd.xboxswitch` 实例和 `/etc/xboxswitch.key`；不会卸载现成的 Xbox 下载助手，也不影响雷神插件。

## 从源码构建

在 Linux 构建环境中使用 OpenWrt ImageBuilder 自带的主机版 `apk`，以 root 身份打包，确保安装文件的属主为 root。

```sh
sudo python3 -B build_apk.py /path/to/imagebuilder/staging_dir/host/bin/apk
```

输出为 `dist/xboxdownload-switch-1.0.0-r2026122801.apk`。GitHub Actions 的「Build OpenWrt APK」也会生成 APK 和 SHA256 校验文件。

构建 IPK 只需要 Python 3。

```sh
python3 build_ipk.py
```

输出在 `dist/xboxdownload-switch_1.0.0-2026122801_all.ipk`。包结构为 OpenWrt/iStoreOS 使用的 gzip + GNU tar，内含 `debian-binary`、`data.tar.gz`、`control.tar.gz`。

## 旧版兼容性与验证

- 已在实际 iStoreOS 24.10.8（opkg）上验证现成 Xbox 下载助手的启停流程和 `2504` 手机控制；
- `2505` 加固 CGI 的 `PATH`/`nft` 路径；`2506` 增加首次升级自动清理残留 `enabled` 状态；`2507` 新增绿色渐变 X 主屏幕图标；`2508` 让页面左上角标记与桌面图标同款；`2509` 图标改成全出血渐变铺满、去掉白边；`2510` 恢复最早版式与尺寸，只把 X 改成白色；`2511` 手机页新增逐设备加速开关；
- CGI 已用 ShellCheck（busybox 方言）检查无警告，页面 JS 已用 Node 语法检查并通过模拟交互测试，IPK 容器/权限/内容已校验；
- 不同 OpenWrt 版本的 uhttpd/procd 可能有差异，遇到问题请附 `logread`、`uci show uhttpd.xboxswitch` 和 `opkg list-installed` 输出反馈。

## 致谢与许可

- 配合使用的下载加速功能来自 [Zachery-Liu/luci-app-xboxdownload-openwrt](https://github.com/Zachery-Liu/luci-app-xboxdownload-openwrt)，本项目不是它的官方组件，也不包含它的源代码；
- 本配套开关代码采用 MIT License，见 [LICENSE](LICENSE)。
