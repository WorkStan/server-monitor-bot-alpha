import os
import time
import requests
import psutil
import shutil
import yaml
import threading
import signal
import sys
import atexit

TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

# Загружаем конфиг
with open("config.yaml", "r") as f:
    config = yaml.safe_load(f)

CHECK_INTERVAL = config.get("check_interval", 300)
checks = config.get("checks", {})

last_ip = None
last_update_id = None

def send_message(text: str):
    """Отправка сообщения в Telegram"""
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    try:
        requests.post(url, data={"chat_id": CHAT_ID, "text": text})
    except Exception as e:
        print(f"Ошибка отправки: {e}")

def get_public_ip():
    """Получение текущего внешнего IP"""
    try:
        return requests.get("https://api.ipify.org").text.strip()
    except:
        return None

def check_ip_change():
    global last_ip
    current_ip = get_public_ip()
    if current_ip and current_ip != last_ip:
        send_message(f"🌐 Новый IP сервера: {current_ip}")
        last_ip = current_ip

def check_disk_usage():
    total, used, free = shutil.disk_usage("/")
    percent_used = used / total * 100
    threshold = checks["disk_usage"].get("threshold", 90)
    if percent_used > threshold:
        send_message(f"💾 Диск почти заполнен! Использовано {percent_used:.1f}%")
    return percent_used

def check_memory_usage():
    mem = psutil.virtual_memory()
    threshold = checks["memory_usage"].get("threshold", 90)
    if mem.percent > threshold:
        send_message(f"🧠 Память на исходе! Использовано {mem.percent:.1f}%")
    return mem.percent

def check_cpu_load():
    load = psutil.cpu_percent(interval=1)
    threshold = checks["cpu_load"].get("threshold", 90)
    if load > threshold:
        send_message(f"🔥 Высокая загрузка CPU: {load:.1f}%")
    return load

def get_status():
    ip = get_public_ip()
    disk = check_disk_usage()
    mem = check_memory_usage()
    cpu = check_cpu_load()
    return (
        f"📊 Статус сервера:\n"
        f"🌐 IP: {ip}\n"
        f"💾 Диск: {disk:.1f}%\n"
        f"🧠 Память: {mem:.1f}%\n"
        f"🔥 CPU: {cpu:.1f}%"
    )

def handle_commands():
    global last_update_id
    url = f"https://api.telegram.org/bot{TOKEN}/getUpdates"
    try:
        resp = requests.get(url, params={"timeout": 10}).json()
        if "result" in resp:
            for update in resp["result"]:
                update_id = update["update_id"]
                if last_update_id is None or update_id > last_update_id:
                    last_update_id = update_id
                    message = update.get("message", {})
                    chat_id = message.get("chat", {}).get("id")
                    text = message.get("text", "")

                    if str(chat_id) == str(CHAT_ID):
                        if text == "/status":
                            send_message(get_status())
                        elif text == "/help":
                            send_message("Команды:\n/status — состояние сервера\n/help — помощь")
    except Exception as e:
        print(f"Ошибка обработки команд: {e}")

def monitor_loop():
    send_message("✅ Мониторинг сервера запущен")
    while True:
        if checks.get("ip_change", False):
            check_ip_change()
        if checks.get("disk_usage", {}).get("enabled", False):
            check_disk_usage()
        if checks.get("memory_usage", {}).get("enabled", False):
            check_memory_usage()
        if checks.get("cpu_load", {}).get("enabled", False):
            check_cpu_load()
        time.sleep(CHECK_INTERVAL)

def command_loop():
    while True:
        handle_commands()
        time.sleep(5)

def on_exit(*args):
    """Сообщение при завершении работы"""
    try:
        send_message("🛑 Мониторинг сервера остановлен")
    except:
        pass
    time.sleep(2)
    os._exit(0)

def main():
    # Регистрируем обработчики выхода
    atexit.register(on_exit)
    signal.signal(signal.SIGINT, on_exit)   # Ctrl+C
    signal.signal(signal.SIGTERM, on_exit)  # docker stop

    t1 = threading.Thread(target=monitor_loop, daemon=True)
    t2 = threading.Thread(target=command_loop, daemon=True)
    t1.start()
    t2.start()
    t1.join()
    t2.join()

if __name__ == "__main__":
    main()
