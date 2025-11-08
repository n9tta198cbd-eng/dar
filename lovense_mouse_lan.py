#!/usr/bin/env python3
"""
Lovense Mouse Control - LAN API версия
Работает через Lovense Connect (локальное приложение)
"""

import time
import requests
from pynput import mouse
from threading import Thread, Lock
import sys
import json

class LovenseMouseControllerLAN:
    def __init__(self, lan_ip="127.0.0.1", lan_port=20010):
        """
        Инициализация контроллера для LAN API

        Args:
            lan_ip: IP адрес где запущен Lovense Connect
            lan_port: Порт Lovense Connect (обычно 20010)
        """
        self.lan_url = f"https://{lan_ip}:{lan_port}/command"
        self.is_pressed = False
        self.press_start_time = 0
        self.current_intensity = 0
        self.lock = Lock()
        self.running = True
        self.toys = []

        # Настройки
        self.max_duration = 10.0  # Максимальная длительность для достижения 100%
        self.min_intensity = 0    # Минимальная интенсивность (0-20)
        self.max_intensity = 20   # Максимальная интенсивность (0-20)
        self.update_interval = 0.1  # Интервал обновления

    def get_toys(self):
        """Получает список подключенных игрушек"""
        try:
            response = requests.post(
                self.lan_url,
                json={"command": "GetToys"},
                verify=False,  # LAN API использует self-signed сертификат
                timeout=5
            )

            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 200 and result.get("data"):
                    toys = result["data"].get("toys", {})
                    self.toys = list(toys.keys())
                    print(f"[OK] Найдено игрушек: {len(self.toys)}")
                    for toy_id, toy_info in toys.items():
                        print(f"  - {toy_info.get('name', 'Unknown')} (ID: {toy_id})")
                    return True
                else:
                    print(f"[WARNING] Игрушки не найдены: {result}")
                    return False
            else:
                print(f"[ERROR] Не удалось получить список игрушек: {response.status_code}")
                return False

        except requests.exceptions.SSLError:
            print("[INFO] SSL ошибка - это нормально для LAN API, повторная попытка...")
            # Повторяем с verify=False
            return self.get_toys()
        except Exception as e:
            print(f"[ERROR] Ошибка при получении списка игрушек: {e}")
            return False

    def calculate_intensity(self, duration):
        """Рассчитывает интенсивность на основе длительности нажатия"""
        progress = min(duration / self.max_duration, 1.0)
        intensity = int(self.min_intensity + (self.max_intensity - self.min_intensity) * progress)
        return max(0, min(20, intensity))

    def send_vibrate_command(self, intensity):
        """Отправляет команду вибрации через LAN API"""
        if not self.toys:
            print("[WARNING] Нет подключенных игрушек")
            return False

        try:
            # Формируем команду для всех подключенных игрушек
            for toy_id in self.toys:
                data = {
                    "command": "Function",
                    "action": f"Vibrate:{intensity}",
                    "timeSec": 1,  # Короткое время, так как мы постоянно обновляем
                    "loopRunningSec": 0,
                    "loopPauseSec": 0,
                    "toy": toy_id,
                    "apiVer": 1
                }

                response = requests.post(
                    self.lan_url,
                    json=data,
                    verify=False,
                    timeout=2
                )

                if response.status_code == 200:
                    result = response.json()
                    if result.get("code") == 200:
                        return True

            return False

        except Exception as e:
            print(f"[ERROR] Ошибка при отправке команды: {e}")
            return False

    def update_vibration(self):
        """Постоянно обновляет вибрацию пока кнопка нажата"""
        last_intensity = -1

        while self.running:
            if self.is_pressed:
                with self.lock:
                    duration = time.time() - self.press_start_time
                    intensity = self.calculate_intensity(duration)

                    if intensity != last_intensity:
                        self.current_intensity = intensity
                        success = self.send_vibrate_command(intensity)

                        if success:
                            last_intensity = intensity
                            # Показываем прогресс
                            progress = int((intensity / self.max_intensity) * 20)
                            bar = "█" * progress + "░" * (20 - progress)
                            print(f"[{duration:.1f}s] {bar} {intensity}/20")
            else:
                # Сброс когда кнопка отпущена
                if last_intensity != 0:
                    self.send_vibrate_command(0)
                    last_intensity = 0
                    print("[RELEASED] Вибрация остановлена")

            time.sleep(self.update_interval)

    def on_click(self, x, y, button, pressed):
        """Обработчик событий мыши"""
        if button == mouse.Button.left:
            with self.lock:
                if pressed:
                    self.is_pressed = True
                    self.press_start_time = time.time()
                    print("\n[PRESSED] Левая кнопка мыши нажата")
                else:
                    self.is_pressed = False
                    duration = time.time() - self.press_start_time
                    print(f"[RELEASED] Длительность нажатия: {duration:.2f}s")

    def run(self):
        """Запускает контроллер"""
        print("=" * 60)
        print("Lovense Mouse Controller v1.0 - LAN API")
        print("=" * 60)
        print(f"LAN URL: {self.lan_url}")
        print(f"Диапазон интенсивности: {self.min_intensity}-{self.max_intensity}")
        print(f"Максимальная длительность: {self.max_duration}s")
        print("-" * 60)

        # Отключаем предупреждения SSL (для локального самоподписанного сертификата)
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

        # Проверяем подключение и получаем игрушки
        print("\nПоиск подключенных игрушек...")
        if not self.get_toys():
            print("\n[ERROR] Не удалось найти игрушки!")
            print("\nУбедитесь что:")
            print("1. Lovense Connect запущен на этом компьютере")
            print("2. Game Mode включен в настройках Lovense Connect")
            print("3. Игрушка подключена к Lovense Connect")
            print("\nСм. инструкцию: https://github.com/lovense/Standard_solutions")
            sys.exit(1)

        print("-" * 60)
        print("ИНСТРУКЦИЯ:")
        print("1. Нажмите и удерживайте ЛЕВУЮ кнопку мыши")
        print("2. Чем дольше держите, тем сильнее вибрация")
        print("3. Отпустите кнопку для остановки")
        print("4. Нажмите Ctrl+C для выхода")
        print("-" * 60)
        print("\nЗапуск...")

        # Запускаем поток обновления вибрации
        vibration_thread = Thread(target=self.update_vibration, daemon=True)
        vibration_thread.start()

        # Запускаем слушатель мыши
        try:
            with mouse.Listener(on_click=self.on_click) as listener:
                print("[OK] Слушатель мыши активен!\n")
                listener.join()
        except KeyboardInterrupt:
            print("\n[EXIT] Программа остановлена пользователем")
        finally:
            self.running = False
            self.send_vibrate_command(0)
            print("[CLEANUP] Вибрация остановлена, программа завершена")


def main():
    """Главная функция"""
    lan_ip = "127.0.0.1"
    lan_port = 20010

    if len(sys.argv) >= 2:
        lan_ip = sys.argv[1]
    if len(sys.argv) >= 3:
        lan_port = int(sys.argv[2])

    print(f"\nИспользование: python lovense_mouse_lan.py [IP] [PORT]")
    print(f"По умолчанию: {lan_ip}:{lan_port}\n")

    # Проверка зависимостей
    try:
        import pynput
        import requests
    except ImportError as e:
        print(f"[ERROR] Отсутствует необходимая библиотека: {e}")
        print("\nУстановите зависимости:")
        print("pip install pynput requests")
        sys.exit(1)

    controller = LovenseMouseControllerLAN(lan_ip, lan_port)
    controller.run()


if __name__ == "__main__":
    main()
