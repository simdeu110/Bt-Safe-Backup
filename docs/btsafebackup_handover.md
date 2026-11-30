# btsafebackup 插件开发交接日志

**交接日期：** 2026-11-30  
**当前状态：** 暂停开发，保持现有版本运行  
**插件目录：** `[BT_PANEL_PLUGIN_DIR]/btsafebackup/`  
**Python：** `[BT_PANEL_PYTHON]`

## 1. 当前项目状态

本轮开发暂时结束，插件保持当前状态使用。

Telegram Bot 通知已经配置成功，插件后台测试消息发送成功。

目前建议：
- 暂停代码修改。
- 不重装插件。
- 不调整现有备份配置。
- 不修改 FTPS 配置。
- 等待正常定时备份运行，观察实际结果。
- 暂时不人为制造备份失败来测试告警。

注意：Telegram 测试消息成功，不等于已经完成真实备份失败触发的完整生产告警验证。

## 2. 服务器环境

插件目录：

`[BT_PANEL_PLUGIN_DIR]/btsafebackup/`

主要文件：

- `btsafebackup_main.py`
- `index.html`
- `lib/core.py`
- `worker.py`
- `config/settings.json`
- `config/telegram.json`
- `logs/backup.log`
- `logs/cron.log`
- `data/history.sqlite3`

Python：

`[BT_PANEL_PYTHON]`

当前插件页面、后端接口及 info.json 中的版本均为 0.1.2。

## 3. 已完成的备份功能

### FTPS

- 使用显式 FTPS（AUTH TLS）。
- 服务器连接测试成功。
- 地址：`[SERVER_IP_REDACTED]`
- 端口：21。
- TLS 证书 SHA256 pin 已配置。
- 强制 `verify_tls=True`。
- 数据通道使用 `PROT P`。
- 上传后执行 SHA256 回读校验。

禁止关闭 TLS 验证，禁止无理由重置证书指纹、账号和密码。

### 网站和数据库备份

- 网站完整 ZIP/TAR.GZ 备份。
- 数据库独立 SQL/SQL.GZ 备份。
- 手动备份和 Cron 曾经运行成功。
- 数据库连接使用本机 MySQL。
- 数据库密码只在服务器端读取，不传给浏览器。

宝塔数据库字段读取已修复，使用：

```python
raw_rows = public.M('databases').field(
    'id,name,username,password,sid,db_type,type'
).select() if public else []
```

### 历史记录

- SQLite 数据库：`data/history.sqlite3`
- 历史表：`backup_history`
- 网站和数据库分别记录。
- 每页 20 条。
- 支持 all、website、database、failed 分类筛选。
- 页面显示失败数量、失败总数、最近失败详情。
- 历史通知状态包括：
  - pending
  - sent
  - failed
  - disabled
  - suppressed
  - not_required

禁止删除历史记录、模拟数据和自检记录。

## 4. Telegram 通知

用户已决定采用 Telegram Bot，不再使用宝塔邮件 SMTP。

### 配置

配置文件：

`config/telegram.json`

权限：

`0600`

Token 和 Chat ID 仅保存在服务器端。

Bot：

- 用户名：`BT_Backup_Notice_bot`
- 名称：`BT_Backup_Notice`
- Chat ID：`6375247066`
- 类型：private

不要在日志、聊天记录或 GitHub 仓库中暴露 Bot Token。

### 已验证结果

1. Token 格式正确。
2. Telegram `getMe` 验证成功。
3. 服务器 HTTPS 连接成功。
4. 最初 `getChat` 返回 `chat not found`。
5. 用户在 Telegram 中打开 Bot 并点击 `/start`。
6. 再次点击插件后台测试，显示：

**Telegram 测试消息发送成功。**

7. `getUpdates` 返回 Chat ID `6375247066`，类型 `private`。

初次失败原因是用户尚未启动 Bot 私聊，不是 Token 无效。

### 通知逻辑

- 网站或数据库备份失败时通知。
- 备份成功不通知。
- 同一个对象持续失败时去重。
- 通知未成功时允许后续重试。
- 故障恢复后再次失败允许重新告警。
- Telegram 发送失败不能影响备份流程。
- 通知状态写入历史记录。

## 5. Telegram 相关代码

`lib/core.py` 已增加：

- `_telegram_read_config`
- `get_telegram_config_status`
- `save_telegram_config`
- `_telegram_send_text`
- `send_telegram_failure_alert`
- `send_test_telegram_alert`
- `process_backup_failure`

`btsafebackup_main.py` 已增加：

- Telegram 配置状态读取。
- `save_telegram_config`
- `test_telegram`

`index.html` 已增加：

- Bot Token 输入框。
- Chat ID 输入框。
- Telegram 配置保存流程。
- Telegram 测试按钮。
- Token 不回显。
- Token 留空时保留服务器已保存的 Token。

使用 Python 标准库 urllib 调用 Telegram HTTPS API，不需要额外安装依赖。

## 6. 已完成的测试

- Python 文件编译检查通过。
- Telegram Token 验证成功。
- Telegram 后台测试消息发送成功。
- 配置状态不向前端返回 Token。
- 告警去重状态机离线测试通过：
  1. 首次失败应通知。
  2. 通知未成功时允许重试。
  3. 通知成功后持续失败应抑制重复通知。
  4. 恢复后再次失败应重新通知。
- 离线测试使用临时 SQLite 数据库，没有修改生产历史数据库。

尚未验证：真实备份任务失败后完整触发 Telegram 告警的生产闭环。

## 7. 修改前安全要求

后续 AI 必须遵守：

1. 修改前备份原文件。
2. 补丁必须唯一匹配检查。
3. 原子写入。
4. 保留原文件权限。
5. 执行 py_compile。
6. 先检查再修改，不要盲目覆盖文件。
7. 不重装插件。
8. 不删除任何本地或远端备份。
9. 不清理历史记录。
10. 不覆盖 settings.json。
11. 不修改现有 FTPS 账号、密码和证书指纹。
12. 不修改用户现有 Cron。
13. 不泄露 Telegram Token、数据库密码或 FTPS 密码。
14. 未经用户明确同意，不发送真实 Telegram 消息。

所有修改优先采用可回滚的小补丁，不进行无必要的重构。

## 8. 重要修改备份目录

服务器上已有以下备份目录：

- `backup_before_telegram_20261130_065602`
- `backup_before_telegram_cleanup_20261130_072526`

以及若干即时备份文件。

不要删除或覆盖这些备份。

## 9. 最后一次 cleanup 后的代码哈希记录

以下是当时记录的 SHA256，后续文件可能变化，使用前必须重新计算：

`btsafebackup_main.py`

`[FINGERPRINT_REDACTED]`

`lib/core.py`

`[FINGERPRINT_REDACTED]`

`index.html` 曾记录：

`[FINGERPRINT_REDACTED]`

注意：HTML 哈希记录早于后端 cleanup，不保证当前仍一致。

## 10. 后续工作建议

当前不要主动修改代码。

先观察下一次正常 Cron 备份：

- 网站备份是否成功。
- 数据库备份是否成功。
- FTPS 上传和校验是否正常。
- 历史记录是否正常。
- 是否出现异常日志。

未来如果真实备份失败，再检查 Telegram 告警是否发送、历史通知状态是否为 sent。

## 11. 给下一位 AI 的说明

请先阅读本交接文档，再了解服务器当前真实文件状态。

当前项目处于暂停开发阶段，优先保证稳定运行。

不要重装、重构、清理、删除历史记录或修改配置。所有后续操作都应先做只读检查，并在用户同意后谨慎实施。

**当前结论：保持现有版本运行，Telegram 测试成功，等待真实备份任务的自然运行结果。**