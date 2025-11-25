#!/usr/bin/env python3
"""
Hurtigruten船票监控脚本
监控从斯沃尔韦尔(SVJ)到特罗姆瑟(TOS)的船票可用性
"""

import json
import sys
import time
import random
import platform
import subprocess
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Set
from urllib.parse import quote, urlencode

try:
    import requests
except ImportError:
    print("错误: 请先安装 requests 库: pip install requests")
    sys.exit(1)

# Windows通知需要额外库
if platform.system() == "Windows":
    try:
        from win10toast import ToastNotifier
    except ImportError:
        print("警告: Windows系统需要安装 win10toast: pip install win10toast")
        print("将使用备用通知方式")


# 配置常量
API_URL = "https://www.hurtigruten.com/nellie-coastal/api/availability"
BASE_URL = "https://www.hurtigruten.com/nb-no/havn-til-havn/bestilling"
FROM_PORT = "SVJ"
TO_PORT = "TOS"
LOCALE = "nb-no"

# 时间间隔选项（秒）
INTERVAL_OPTIONS = {
    "10min": 600,
    "20min": 1200,
    "30min": 1800,
    "1h": 3600
}


class NotificationManager:
    """系统通知管理器"""
    
    def __init__(self):
        self.system = platform.system()
        if self.system == "Windows":
            try:
                self.toaster = ToastNotifier()
            except:
                self.toaster = None
        else:
            self.toaster = None
    
    def send(self, title: str, message: str):
        """发送系统通知"""
        if self.system == "Darwin":  # macOS
            try:
                script = f'''
                display notification "{message}" with title "{title}"
                '''
                subprocess.run(["osascript", "-e", script], check=False)
            except Exception as e:
                print(f"通知发送失败: {e}")
        elif self.system == "Windows":
            if self.toaster:
                try:
                    self.toaster.show_toast(title, message, duration=10)
                except Exception as e:
                    print(f"通知发送失败: {e}")
            else:
                print(f"通知: {title} - {message}")
        else:  # Linux或其他
            print(f"通知: {title} - {message}")


class TicketMonitor:
    """船票监控器"""
    
    def __init__(self, interval: int, adults: int, dates: List[str]):
        self.interval = interval
        self.adults = adults
        self.dates = dates
        self.notifier = NotificationManager()
        self.notified_tickets: Set[str] = set()  # 用于去重
        
    def parse_date(self, date_str: str) -> datetime:
        """解析日期字符串为datetime对象"""
        try:
            return datetime.strptime(date_str.strip(), "%Y-%m-%d")
        except ValueError:
            raise ValueError(f"日期格式错误: {date_str}，应为 YYYY-MM-DD")
    
    def format_date_for_api(self, date: datetime) -> tuple:
        """将日期格式化为API需要的格式（UTC时间）"""
        # 从示例看，查询2026-02-17时：
        # fromDate: "2026-02-16T22:00:00.000Z" (目标日期前一天的22:00 UTC)
        # toDate: "2026-02-22T22:00:00.000Z" (目标日期后6天的22:00 UTC)
        # 但为了精确查询特定日期，我们使用：
        # fromDate: 目标日期前一天的22:00 UTC
        # toDate: 目标日期当天的22:00 UTC
        # 这样能覆盖目标日期当天的所有船次
        from_date = (date - timedelta(days=1)).replace(hour=22, minute=0, second=0, microsecond=0)
        to_date = date.replace(hour=22, minute=0, second=0, microsecond=0)
        return from_date, to_date
    
    def build_request_body(self, date: datetime, travel_type: str) -> dict:
        """构建API请求体"""
        from_date, to_date = self.format_date_for_api(date)
        
        body = {
            "searchInterval": "day",
            "locale": LOCALE,
            "automaticPromotionCode": None,
            "promotionCode": None,
            "fromDate": from_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "toDate": to_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "isReturnTrip": False,
            "isViaKirkenes": False,
            "fromPort": FROM_PORT,
            "toPort": TO_PORT,
            "vehicles": {"cars": 0, "motorcycles": 0},
            "requestType": "voyage"
        }
        
        if travel_type == "deckspace":
            body["deckspaces"] = {
                "adults": self.adults,
                "children": 0,
                "infants": 0,
                "companions": 0,
                "students": 0,
                "seniors": 0,
                "militaryServicePersons": 0,
                "wheelchairs": 0,
                "pets": 0
            }
            body["cabins"] = []
        else:  # cabin
            body["deckspaces"] = {
                "adults": 0,
                "children": 0,
                "infants": 0,
                "companions": 0,
                "students": 0,
                "seniors": 0,
                "militaryServicePersons": 0,
                "wheelchairs": 0,
                "pets": 0
            }
            body["cabins"] = [{
                "adults": self.adults,
                "children": 0,
                "infants": 0,
                "companions": 0,
                "students": 0,
                "seniors": 0,
                "militaryServicePersons": 0,
                "wheelchairs": 0,
                "pets": 0
            }]
        
        return body
    
    def build_referer_url(self, date: datetime, travel_type: str) -> str:
        """构建referer URL"""
        start_date = date.replace(hour=2, minute=0, second=0, microsecond=0)
        return_date = date + timedelta(days=6)
        
        search_data = {
            "locale": LOCALE,
            "searchUnit": "day",
            "startDate": start_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "returnDate": return_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "promotionCode": None,
            "fromPort": FROM_PORT,
            "toPort": TO_PORT,
            "vehicles": {"cars": 0, "motorcycles": 0},
            "isViaKirkenes": False,
            "cabins": [{
                "adults": self.adults,
                "children": 0,
                "infants": 0,
                "companions": 0,
                "students": 0,
                "seniors": 0,
                "militaryServicePersons": 0,
                "wheelchairs": 0,
                "pets": 0
            }],
            "travelType": travel_type,
            "voyageSlug": "",
            "isRoundtrip": False,
            "isDeckSpace": (travel_type == "deckspace"),
            "automaticPromotionCode": None
        }
        
        # 双重URL编码
        encoded = quote(json.dumps(search_data))
        encoded = quote(encoded)
        return f"{BASE_URL}?searchData={encoded}"
    
    def query_availability(self, date: datetime, travel_type: str) -> Optional[List[Dict]]:
        """查询可用性"""
        try:
            body = self.build_request_body(date, travel_type)
            referer = self.build_referer_url(date, travel_type)
            
            headers = {
                "accept": "*/*",
                "content-type": "application/json",
                "origin": "https://www.hurtigruten.com",
                "referer": referer,
                "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36"
            }
            
            response = requests.post(API_URL, json=body, headers=headers, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"  ❌ 请求失败: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"  ❌ JSON解析失败: {e}")
            return None
        except Exception as e:
            print(f"  ❌ 未知错误: {e}")
            return None
    
    def check_date_match(self, result_date: str, target_date: datetime) -> bool:
        """检查结果中的日期是否匹配目标日期"""
        try:
            # 解析API返回的日期
            result_dt = datetime.fromisoformat(result_date.replace("Z", "+00:00"))
            # 比较日期部分（忽略时间）
            return result_dt.date() == target_date.date()
        except:
            return False
    
    def build_booking_url(self, date: datetime, travel_type: str) -> str:
        """构建预订URL"""
        start_date = date.replace(hour=2, minute=0, second=0, microsecond=0)
        return_date = date + timedelta(days=6)
        
        search_data = {
            "locale": LOCALE,
            "searchUnit": "day",
            "startDate": start_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "returnDate": return_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "promotionCode": None,
            "fromPort": FROM_PORT,
            "toPort": TO_PORT,
            "vehicles": {"cars": 0, "motorcycles": 0},
            "isViaKirkenes": False,
            "cabins": [{
                "adults": self.adults,
                "children": 0,
                "infants": 0,
                "companions": 0,
                "students": 0,
                "seniors": 0,
                "militaryServicePersons": 0,
                "wheelchairs": 0,
                "pets": 0
            }],
            "travelType": travel_type,
            "voyageSlug": "",
            "isRoundtrip": False,
            "isDeckSpace": (travel_type == "deckspace"),
            "automaticPromotionCode": None
        }
        
        # 双重URL编码
        encoded = quote(json.dumps(search_data))
        encoded = quote(encoded)
        return f"{BASE_URL}?searchData={encoded}"
    
    def process_results(self, results: List[Dict], date: datetime, travel_type: str) -> bool:
        """处理查询结果，返回是否有票"""
        if not results:
            return False
        
        found_tickets = []
        for result in results:
            # 检查日期是否匹配
            if self.check_date_match(result.get("date", ""), date):
                # 生成唯一标识
                quote_id = result.get("quoteId", "")
                voyage_id = result.get("voyageId", "")
                date_str = result.get("date", "")
                unique_id = f"{quote_id}_{voyage_id}_{date_str}"
                
                # 去重检查
                if unique_id not in self.notified_tickets:
                    found_tickets.append((result, unique_id))
        
        if found_tickets:
            for result, unique_id in found_tickets:
                self.notified_tickets.add(unique_id)
                self.print_ticket_info(result, date, travel_type)
                self.send_notification(result, date, travel_type)
            return True
        
        return False
    
    def print_ticket_info(self, result: Dict, date: datetime, travel_type: str):
        """打印船票信息"""
        print("\n" + "="*60)
        print("🎫 找到船票！")
        print("="*60)
        print(f"查询日期: {date.strftime('%Y-%m-%d')}")
        print(f"船名: {result.get('shipName', 'N/A')}")
        print(f"出发时间: {self.format_datetime(result.get('departureDateTime', ''))}")
        print(f"到达时间: {self.format_datetime(result.get('arrivalDateTime', ''))}")
        print(f"价格: {result.get('price', 0)} {result.get('currency', 'NOK')}")
        print(f"舱位类型: {travel_type}")
        
        # 如果是cabin，显示可用的舱位类型
        if travel_type == "cabin":
            available_cabins = [
                cat.get("cabinCategory", "")
                for cat in result.get("categoryPrices", [])
                if cat.get("isAvailable", False)
            ]
            if available_cabins:
                print(f"可用舱位: {', '.join(available_cabins)}")
        
        booking_url = self.build_booking_url(date, travel_type)
        print(f"预订URL: {booking_url}")
        print("="*60 + "\n")
    
    def format_datetime(self, dt_str: str) -> str:
        """格式化日期时间字符串"""
        try:
            dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
            return dt.strftime("%Y-%m-%d %H:%M")
        except:
            return dt_str
    
    def send_notification(self, result: Dict, date: datetime, travel_type: str):
        """发送系统通知"""
        ship_name = result.get("shipName", "Unknown")
        price = result.get("price", 0)
        currency = result.get("currency", "NOK")
        
        title = "🎫 找到船票！"
        message = f"{date.strftime('%Y-%m-%d')}, {ship_name}, {price} {currency}"
        
        self.notifier.send(title, message)
    
    def run_single_check(self) -> bool:
        """执行一次完整的检查，返回是否找到票"""
        found_any = False
        
        for date_str in self.dates:
            try:
                date = self.parse_date(date_str)
                print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 查询 {date_str}...")
                
                # 查询deckspace
                print(f"  → 查询甲板空间 (deckspace)...")
                deckspace_results = self.query_availability(date, "deckspace")
                if deckspace_results and self.process_results(deckspace_results, date, "deckspace"):
                    found_any = True
                
                # 查询cabin
                print(f"  → 查询船舱 (cabin)...")
                cabin_results = self.query_availability(date, "cabin")
                if cabin_results and self.process_results(cabin_results, date, "cabin"):
                    found_any = True
                
            except ValueError as e:
                print(f"  ❌ {e}")
            except Exception as e:
                print(f"  ❌ 查询 {date_str} 时出错: {e}")
        
        return found_any
    
    def run(self):
        """运行监控循环"""
        print("\n" + "="*60)
        print("🚢 Hurtigruten 船票监控")
        print("="*60)
        print(f"出发港口: {FROM_PORT} (斯沃尔韦尔)")
        print(f"到达港口: {TO_PORT} (特罗姆瑟)")
        print(f"成人数量: {self.adults}")
        print(f"监控日期: {', '.join(self.dates)}")
        print(f"轮询间隔: {self.interval // 60} 分钟")
        print("="*60)
        print("按 Ctrl+C 停止监控\n")
        
        try:
            while True:
                # 计算下次查询时间
                next_check = datetime.now() + timedelta(seconds=self.interval)
                print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 开始查询...")
                print(f"下次查询时间: {next_check.strftime('%Y-%m-%d %H:%M:%S')}")
                
                # 执行检查
                if self.run_single_check():
                    print("\n✅ 找到船票！监控结束。")
                    break
                
                # 计算等待时间（加入随机波动）
                wait_time = self.interval + random.randint(1, 10)
                print(f"\n等待 {wait_time} 秒后进行下次查询...")
                
                # 等待（支持Ctrl+C中断）
                try:
                    time.sleep(wait_time)
                except KeyboardInterrupt:
                    print("\n\n监控已停止。")
                    break
                    
        except KeyboardInterrupt:
            print("\n\n监控已停止。")


def get_interval() -> int:
    """获取用户选择的时间间隔"""
    print("\n请选择轮询时间间隔:")
    options = list(INTERVAL_OPTIONS.keys())
    for i, opt in enumerate(options, 1):
        print(f"  {i}. {opt}")
    
    while True:
        try:
            choice = input("\n请输入选项 (1-4): ").strip()
            if choice in options:
                return INTERVAL_OPTIONS[choice]
            elif choice.isdigit() and 1 <= int(choice) <= len(options):
                return INTERVAL_OPTIONS[options[int(choice) - 1]]
            else:
                print("无效选项，请重新输入。")
        except KeyboardInterrupt:
            print("\n\n已取消。")
            sys.exit(0)


def get_adults() -> int:
    """获取成人数量"""
    while True:
        try:
            adults_str = input("\n请输入成人数量 (默认2): ").strip()
            if not adults_str:
                return 2
            adults = int(adults_str)
            if adults > 0:
                return adults
            else:
                print("成人数量必须大于0，请重新输入。")
        except ValueError:
            print("请输入有效的数字。")
        except KeyboardInterrupt:
            print("\n\n已取消。")
            sys.exit(0)


def get_dates() -> List[str]:
    """获取出发日期列表"""
    while True:
        try:
            dates_str = input("\n请输入出发日期 (格式: YYYY-MM-DD，多个日期用逗号分隔): ").strip()
            if not dates_str:
                print("日期不能为空，请重新输入。")
                continue
            
            dates = [d.strip() for d in dates_str.split(",")]
            # 验证日期格式
            for date_str in dates:
                datetime.strptime(date_str, "%Y-%m-%d")
            
            return dates
        except ValueError as e:
            print(f"日期格式错误: {e}，请使用 YYYY-MM-DD 格式。")
        except KeyboardInterrupt:
            print("\n\n已取消。")
            sys.exit(0)


def main():
    """主函数"""
    print("="*60)
    print("🚢 Hurtigruten 船票监控工具")
    print("="*60)
    
    # 获取用户输入
    interval = get_interval()
    adults = get_adults()
    dates = get_dates()
    
    # 创建监控器并运行
    monitor = TicketMonitor(interval, adults, dates)
    monitor.run()


if __name__ == "__main__":
    main()

