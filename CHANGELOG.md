# 更新记录

## 1.0.0-2026122506

- 安装/升级时自动清理现成插件的残留状态：若 `enabled=1` 但服务没有真正就绪，则停止残留并重置 `enabled=0`；正常运行中的实例不受影响。
- 包含 2504 的 `enabled` 同步管理与 2505 的 CGI `PATH` / `/usr/sbin/nft` 加固。

## 1.0.0-2026122505

- CGI 显式设置 `PATH=/usr/sbin:/usr/bin:/sbin:/bin`，优先使用 `/usr/sbin/nft`，避免 uhttpd 最小环境下找不到 `nft` 导致运行状态误判。

## 1.0.0-2026122504

- 一键开启：设置 `xboxdownload_openwrt.main.enabled=1` 后启动；
- 一键关闭：停止服务并设置 `enabled=0`，避免重启后自动启动与 PassWall / 雷神 TUN 冲突；
- 启动 20 秒未就绪时自动停止并回滚 `enabled=0`；
- 页面区分运行中 / 启动中未就绪 / 已停止。

## 1.0.0-2026122503

- 修复 `status` 分支缺少 CGI 响应头导致 uhttpd 返回 502 Bad Gateway 的问题。

## 1.0.0-2026122502

- 网页内部接口请求改用 URL 参数传访问密钥，兼容不导出自定义 HTTP 头的 uhttpd；
- 读取密钥文件时容忍 CRLF。

## 1.0.0-2026122501

- 首个版本：局域网手机页面、随机访问密钥、独立 `uhttpd.xboxswitch` 实例、一键启停现成 `xboxdownload_openwrt` 服务。
