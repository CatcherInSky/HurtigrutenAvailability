# Hurtigruten 船票监控工具

自动监控 Hurtigruten 游轮从斯沃尔韦尔(SVJ)到特罗姆瑟(TOS)的船票可用性。

## 快速开始 Get Started

```bash
  python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt
  source venv/bin/activate && python hurtigruten_monitor.py
```

## 功能特性

- 🔍 同时监控甲板空间（deckspace）和船舱（cabin）两种类型
- 📅 支持多个日期同时监控
- 🔔 找到船票时自动发送系统通知（macOS/Windows）
- 🔄 自动轮询，可设置时间间隔
- 🛡️ 智能去重，避免重复通知
- ⚡ 请求间隔随机波动，降低被识别风险

## 安装

### 1. 创建虚拟环境（推荐）

```bash
python3 -m venv venv
```

### 2. 激活虚拟环境

**macOS/Linux:**
```bash
source venv/bin/activate
```

**Windows:**
```bash
venv\Scripts\activate
```

### 3. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

**注意**：
- macOS/Linux: 只需安装 `requests`
- Windows: 会自动安装 `win10toast`（用于系统通知）

### 4. 设置脚本执行权限（macOS/Linux，可选）

```bash
chmod +x hurtigruten_monitor.py
```

### 替代方案：不使用虚拟环境

如果不想使用虚拟环境，可以使用 `--user` 标志：

```bash
python3 -m pip install --user -r requirements.txt
```

或者使用 `pip3`：

```bash
pip3 install --user -r requirements.txt
```

## 使用方法

### 运行脚本

**如果使用虚拟环境，先激活：**

```bash
source venv/bin/activate  # macOS/Linux
# 或
venv\Scripts\activate     # Windows
```

**然后运行：**

```bash
python hurtigruten_monitor.py
```

或者（如果已设置执行权限）：

```bash
./hurtigruten_monitor.py
```

**如果不使用虚拟环境：**

```bash
python3 hurtigruten_monitor.py
```

### 交互流程

1. **选择轮询时间间隔**
   - 10min
   - 20min
   - 30min
   - 1h

2. **输入成人数量**
   - 输入数字（默认：2）
   - 按回车使用默认值

3. **输入出发日期**
   - 格式：`YYYY-MM-DD`
   - 多个日期用逗号分隔
   - 示例：`2026-02-17,2026-02-18`

4. **开始监控**
   - 脚本会自动轮询查询
   - 找到船票时会：
     - 在命令行打印详细信息
     - 发送系统通知
     - 自动结束监控
   - 按 `Ctrl+C` 可随时停止

## 输出示例

当找到船票时，会显示：

```
============================================================
🎫 找到船票！
============================================================
查询日期: 2026-02-17
船名: MS Kong Harald
出发时间: 2026-02-17 21:15
到达时间: 2026-02-18 13:15
价格: 1153 NOK
舱位类型: deckspace
预订URL: https://www.hurtigruten.com/nb-no/havn-til-havn/bestilling?searchData=...
============================================================
```

## 系统通知

- **macOS**: 使用系统原生通知（通过 `osascript`）
- **Windows**: 使用 Toast 通知（需要 `win10toast` 库）
- **Linux**: 显示在命令行

## 技术说明

### 查询策略

- 每个日期会发起 2 个查询请求（deckspace + cabin）
- 多个日期时，每个日期独立查询
- API 返回结果中，只要 `date` 字段匹配用户输入的日期，即视为有票

### 去重机制

使用 `quoteId + voyageId + date` 组合作为唯一标识，避免对同一船次重复发送通知。

### 错误处理

- 网络错误、API 错误不会中断脚本
- 错误信息会显示在控制台
- 脚本会继续下一轮轮询

### 请求优化

- 简化请求头，只保留必要字段
- 轮询间隔随机波动 1-10 秒，降低被识别为爬虫的风险

## 注意事项

1. 首次运行可能需要一些时间获取 Cookie（如果 API 需要）
2. 建议不要设置过短的轮询间隔，避免对服务器造成压力
3. 系统通知功能在不同操作系统上可能有差异
4. 确保网络连接稳定

## 故障排除

### Windows 通知不工作

确保已安装 `win10toast`：

```bash
pip install win10toast
```

### 请求失败

- 检查网络连接
- 确认 API 地址可访问
- 查看错误信息了解具体原因

### 日期格式错误

确保日期格式为 `YYYY-MM-DD`，例如：`2026-02-17`

## 许可证

MIT License
