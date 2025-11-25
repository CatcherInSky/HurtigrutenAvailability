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
from urllib.parse import quote

try:
    import requests
except ImportError:
    print("Error: please install the 'requests' package: pip install requests")
    sys.exit(1)

# Windows通知需要额外库
if platform.system() == "Windows":
    try:
        from win10toast import ToastNotifier
    except ImportError:
        print("Warning: install win10toast for Windows notifications: pip install win10toast")
        print("Fallback to console notifications.")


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

LANGUAGE_MAP = {"1": "zh", "2": "en"}
TRAVEL_PREFERENCE_MAP = {"1": "cabin", "2": "deckspace", "3": "both"}

TEXTS = {
    "zh": {
        "script_title": "🚢 Hurtigruten 船票监控工具",
        "choose_interval": "请选择轮询时间间隔:",
        "interval_input": "请输入选项 (1-4): ",
        "invalid_option": "无效选项，请重新输入。",
        "cancelled": "已取消。",
        "adults_prompt": "请输入成人数量 (默认2): ",
        "adults_invalid": "请输入有效的数字。",
        "adults_positive": "成人数量必须大于0，请重新输入。",
        "dates_prompt": "请输入出发日期 (格式: YYYY-MM-DD，多个日期用逗号分隔): ",
        "dates_empty": "日期不能为空，请重新输入。",
        "dates_invalid": "日期格式错误: {error}，请使用 YYYY-MM-DD 格式。",
        "header_port_from": "出发港口: {port} (斯沃尔韦尔)",
        "header_port_to": "到达港口: {port} (特罗姆瑟)",
        "header_adults": "成人数量: {adults}",
        "header_dates": "监控日期: {dates}",
        "header_interval": "轮询间隔: {minutes} 分钟",
        "stop_hint": "按 Ctrl+C 停止监控",
        "query_start": "开始查询...",
        "next_query_time": "下次查询时间: {time}",
        "querying_date": "查询 {date}...",
        "query_deck": "  → 查询甲板空间 (deckspace)...",
        "query_cabin": "  → 查询船舱 (cabin)...",
        "request_failed": "❌ 请求失败: {error}",
        "json_failed": "❌ JSON解析失败: {error}",
        "unknown_error": "❌ 未知错误: {error}",
        "date_error": "❌ {error}",
        "date_generic_error": "❌ 查询 {date} 时出错: {error}",
        "found_ticket_title": "🎫 找到船票！",
        "ticket_query_date": "查询日期: {date}",
        "ticket_ship_name": "船名: {name}",
        "ticket_departure": "出发时间: {time}",
        "ticket_arrival": "到达时间: {time}",
        "ticket_price": "价格: {price} {currency}",
        "ticket_type": "舱位类型: {type}",
        "ticket_available_cabins": "可用舱位: {cabins}",
        "ticket_booking_url": "预订URL: {url}",
        "notification_message": "{date}, {ship}, {price} {currency}",
        "monitoring_success": "✅ 找到船票！监控结束。",
        "monitoring_stopped": "监控已停止。",
        "wait_countdown": "等待 {seconds} 秒后进行下次查询...",
        "travel_pref_prompt": "请选择查询类型:",
        "travel_pref_options": [
            "  1. 仅查询船舱",
            "  2. 仅查询甲板",
            "  3. 两者都查 (先船舱后甲板)"
        ],
        "travel_pref_input": "请输入选项 (1-3): ",
        "travel_pref_invalid": "无效选项，请重新输入。",
        "travel_type_labels": {
            "cabin": "船舱",
            "deckspace": "甲板"
        }
    },
    "en": {
        "script_title": "🚢 Hurtigruten Ticket Monitor",
        "choose_interval": "Select polling interval:",
        "interval_input": "Enter choice (1-4): ",
        "invalid_option": "Invalid option, please try again.",
        "cancelled": "Cancelled.",
        "adults_prompt": "Enter number of adults (default 2): ",
        "adults_invalid": "Please enter a valid number.",
        "adults_positive": "Adults must be greater than 0. Try again.",
        "dates_prompt": "Enter departure dates (YYYY-MM-DD, comma-separated): ",
        "dates_empty": "Dates cannot be empty. Please try again.",
        "dates_invalid": "Invalid date format: {error}. Use YYYY-MM-DD.",
        "header_port_from": "From port: {port} (Svolvær)",
        "header_port_to": "To port: {port} (Tromsø)",
        "header_adults": "Adults: {adults}",
        "header_dates": "Dates: {dates}",
        "header_interval": "Interval: {minutes} minutes",
        "stop_hint": "Press Ctrl+C to stop",
        "query_start": "Starting query...",
        "next_query_time": "Next query at: {time}",
        "querying_date": "Checking {date}...",
        "query_deck": "  → Checking deck space...",
        "query_cabin": "  → Checking cabins...",
        "request_failed": "❌ Request failed: {error}",
        "json_failed": "❌ JSON parse failed: {error}",
        "unknown_error": "❌ Unknown error: {error}",
        "date_error": "❌ {error}",
        "date_generic_error": "❌ Error checking {date}: {error}",
        "found_ticket_title": "🎫 Ticket found!",
        "ticket_query_date": "Query date: {date}",
        "ticket_ship_name": "Ship: {name}",
        "ticket_departure": "Departure: {time}",
        "ticket_arrival": "Arrival: {time}",
        "ticket_price": "Price: {price} {currency}",
        "ticket_type": "Travel type: {type}",
        "ticket_available_cabins": "Available cabins: {cabins}",
        "ticket_booking_url": "Booking URL: {url}",
        "notification_message": "{date}, {ship}, {price} {currency}",
        "monitoring_success": "✅ Ticket found! Monitoring stopped.",
        "monitoring_stopped": "Monitoring stopped.",
        "wait_countdown": "Next check in {seconds}s...",
        "travel_pref_prompt": "Select travel type:",
        "travel_pref_options": [
            "  1. Cabins only",
            "  2. Deckspace only",
            "  3. Both (cabins first)"
        ],
        "travel_pref_input": "Enter choice (1-3): ",
        "travel_pref_invalid": "Invalid option, please try again.",
        "travel_type_labels": {
            "cabin": "Cabin",
            "deckspace": "Deckspace"
        }
    }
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
                print(f"Notification failed: {e}")
        elif self.system == "Windows":
            if self.toaster:
                try:
                    self.toaster.show_toast(title, message, duration=10)
                except Exception as e:
                    print(f"Notification failed: {e}")
            else:
                print(f"Notification: {title} - {message}")
        else:  # Linux或其他
            print(f"Notification: {title} - {message}")


class TicketMonitor:
    """船票监控器"""
    
    def __init__(self, interval: int, adults: int, dates: List[str], language: str, travel_preference: str):
        self.interval = interval
        self.adults = adults
        self.dates = dates
        self.language = language
        self.strings = TEXTS[language]
        self.travel_preference = travel_preference
        self.notifier = NotificationManager()
        self.notified_tickets: Set[str] = set()  # 用于去重
    
    def t(self, key: str, **kwargs) -> str:
        """获取多语言字符串"""
        template = self.strings[key]
        return template.format(**kwargs)
    
    def travel_label(self, travel_type: str) -> str:
        return self.strings["travel_type_labels"][travel_type]
    
    def travel_sequence(self) -> List[str]:
        if self.travel_preference == "cabin":
            return ["cabin"]
        if self.travel_preference == "deckspace":
            return ["deckspace"]
        return ["cabin", "deckspace"]
    
    def countdown(self, seconds: int):
        """倒计时提示"""
        try:
            for remaining in range(seconds, 0, -1):
                message = self.t("wait_countdown", seconds=remaining)
                print(f"\r{message}", end="", flush=True)
                time.sleep(1)
            print("\r" + " " * 80 + "\r", end="", flush=True)
        except KeyboardInterrupt:
            print("\r" + " " * 80 + "\r", end="", flush=True)
            raise
        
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
            print(f"  {self.t('request_failed', error=e)}")
            return None
        except json.JSONDecodeError as e:
            print(f"  {self.t('json_failed', error=e)}")
            return None
        except Exception as e:
            print(f"  {self.t('unknown_error', error=e)}")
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
        print(self.t("found_ticket_title"))
        print("="*60)
        print(self.t("ticket_query_date", date=date.strftime('%Y-%m-%d')))
        print(self.t("ticket_ship_name", name=result.get('shipName', 'N/A')))
        print(self.t("ticket_departure", time=self.format_datetime(result.get('departureDateTime', ''))))
        print(self.t("ticket_arrival", time=self.format_datetime(result.get('arrivalDateTime', ''))))
        print(self.t("ticket_price", price=result.get('price', 0), currency=result.get('currency', 'NOK')))
        print(self.t("ticket_type", type=self.travel_label(travel_type)))
        
        # 如果是cabin，显示可用的舱位类型
        if travel_type == "cabin":
            available_cabins = [
                cat.get("cabinCategory", "")
                for cat in result.get("categoryPrices", [])
                if cat.get("isAvailable", False)
            ]
            if available_cabins:
                print(self.t("ticket_available_cabins", cabins=", ".join(available_cabins)))
        
        booking_url = self.build_booking_url(date, travel_type)
        print(self.t("ticket_booking_url", url=booking_url))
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
        
        title = self.t("found_ticket_title")
        message = self.t(
            "notification_message",
            date=date.strftime('%Y-%m-%d'),
            ship=ship_name,
            price=price,
            currency=currency
        )
        
        self.notifier.send(title, message)
    
    def run_single_check(self) -> bool:
        """执行一次完整的检查，返回是否找到票"""
        found_any = False
        
        for date_str in self.dates:
            try:
                date = self.parse_date(date_str)
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                print(f"\n[{timestamp}] {self.t('querying_date', date=date_str)}")
                
                for travel_type in self.travel_sequence():
                    if travel_type == "deckspace":
                        print(self.strings["query_deck"])
                    else:
                        print(self.strings["query_cabin"])
                    
                    results = self.query_availability(date, travel_type)
                    if results and self.process_results(results, date, travel_type):
                        found_any = True
                        if self.travel_preference == "both":
                            break
                
                if found_any:
                    break
                
            except ValueError as e:
                print(f"  {self.t('date_error', error=e)}")
            except Exception as e:
                print(f"  {self.t('date_generic_error', date=date_str, error=e)}")
        
        return found_any
    
    def run(self):
        """运行监控循环"""
        print("\n" + "="*60)
        print(self.t("script_title"))
        print("="*60)
        print(self.t("header_port_from", port=FROM_PORT))
        print(self.t("header_port_to", port=TO_PORT))
        print(self.t("header_adults", adults=self.adults))
        print(self.t("header_dates", dates=", ".join(self.dates)))
        print(self.t("header_interval", minutes=self.interval // 60))
        print("="*60)
        print(self.t("stop_hint") + "\n")
        
        try:
            while True:
                # 计算下次查询时间
                next_check = datetime.now() + timedelta(seconds=self.interval)
                now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                print(f"\n[{now_str}] {self.t('query_start')}")
                print(self.t("next_query_time", time=next_check.strftime('%Y-%m-%d %H:%M:%S')))
                
                # 执行检查
                if self.run_single_check():
                    print(f"\n{self.t('monitoring_success')}")
                    break
                
                # 计算等待时间（加入随机波动）
                wait_time = self.interval + random.randint(1, 10)
                print()
                
                # 等待（支持Ctrl+C中断，同时实时刷新倒计时）
                try:
                    self.countdown(wait_time)
                except KeyboardInterrupt:
                    print(f"\n\n{self.t('monitoring_stopped')}")
                    break
                    
        except KeyboardInterrupt:
            print(f"\n\n{self.t('monitoring_stopped')}")


def get_language() -> str:
    """选择语言"""
    print("\n选择语言 / Choose Language")
    print("  1. 中文")
    print("  2. English")
    while True:
        try:
            choice = input("请输入选项 / Enter choice (1-2): ").strip()
            if choice in LANGUAGE_MAP:
                return LANGUAGE_MAP[choice]
            print("无效选项，请重新输入 / Invalid choice, try again.")
        except KeyboardInterrupt:
            print("\n\n已取消 / Cancelled.")
            sys.exit(0)


def get_interval(language: str) -> int:
    """获取用户选择的时间间隔"""
    strings = TEXTS[language]
    print(f"\n{strings['choose_interval']}")
    options = list(INTERVAL_OPTIONS.keys())
    for i, opt in enumerate(options, 1):
        print(f"  {i}. {opt}")
    
    while True:
        try:
            choice = input(f"\n{strings['interval_input']}").strip()
            if choice in options:
                return INTERVAL_OPTIONS[choice]
            elif choice.isdigit() and 1 <= int(choice) <= len(options):
                return INTERVAL_OPTIONS[options[int(choice) - 1]]
            else:
                print(strings["invalid_option"])
        except KeyboardInterrupt:
            print(f"\n\n{strings['cancelled']}")
            sys.exit(0)


def get_adults(language: str) -> int:
    """获取成人数量"""
    strings = TEXTS[language]
    while True:
        try:
            adults_str = input(f"\n{strings['adults_prompt']}").strip()
            if not adults_str:
                return 2
            adults = int(adults_str)
            if adults > 0:
                return adults
            else:
                print(strings["adults_positive"])
        except ValueError:
            print(strings["adults_invalid"])
        except KeyboardInterrupt:
            print(f"\n\n{strings['cancelled']}")
            sys.exit(0)


def get_dates(language: str) -> List[str]:
    """获取出发日期列表"""
    strings = TEXTS[language]
    while True:
        try:
            dates_str = input(f"\n{strings['dates_prompt']}").strip()
            if not dates_str:
                print(strings["dates_empty"])
                continue
            
            dates = [d.strip() for d in dates_str.split(",")]
            # 验证日期格式
            for date_str in dates:
                datetime.strptime(date_str, "%Y-%m-%d")
            
            return dates
        except ValueError as e:
            print(strings["dates_invalid"].format(error=e))
        except KeyboardInterrupt:
            print(f"\n\n{strings['cancelled']}")
            sys.exit(0)


def get_travel_preference(language: str) -> str:
    """选择查询类型"""
    strings = TEXTS[language]
    print(f"\n{strings['travel_pref_prompt']}")
    for line in strings["travel_pref_options"]:
        print(line)
    
    while True:
        try:
            choice = input(f"\n{strings['travel_pref_input']}").strip()
            if choice in TRAVEL_PREFERENCE_MAP:
                return TRAVEL_PREFERENCE_MAP[choice]
            print(strings["travel_pref_invalid"])
        except KeyboardInterrupt:
            print(f"\n\n{strings['cancelled']}")
            sys.exit(0)


def main():
    """主函数"""
    print("="*60)
    print("🚢 Hurtigruten Ticket Monitor / 船票监控工具")
    print("="*60)
    
    language = get_language()
    
    # 获取用户输入
    interval = get_interval(language)
    adults = get_adults(language)
    dates = get_dates(language)
    travel_preference = get_travel_preference(language)
    
    # 创建监控器并运行
    monitor = TicketMonitor(interval, adults, dates, language, travel_preference)
    monitor.run()


if __name__ == "__main__":
    main()

