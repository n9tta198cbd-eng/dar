#!/usr/bin/env python3
"""
Lovense Mouse Control
Отслеживает нажатие левой кнопки мыши и управляет Lovense Domi
Чем дольше нажатие, тем больше мощность вибрации
"""

import time
import requests
from pynput import mouse
from threading import Thread, Lock
import sys

class LovenseMouseController:
    def __init__(self, share_link):
        """
        Инициализация контроллера

        Args:
            share_link: Ссылка формата https://c.lovense-api.com/t2/xxxxx?share_type=103
        """
        self.share_link = share_link
        self.is_pressed = False
        self.press_start_time = 0
        self.current_intensity = 0
        self.lock = Lock()
        self.running = True

        # Настройки
        self.max_duration = 10.0  # Максимальная длительность для достижения 100% (секунды)
        self.min_intensity = 0    # Минимальная интенсивность (0-20)
        self.max_intensity = 20   # Максимальная интенсивность (0-20)
        self.update_interval = 0.1  # Интервал обновления (секунды)

        # Парсим share link
        self.parse_share_link()

    def parse_share_link(self):
        """Парсит share link для извлечения нужных параметров"""
        # Извлекаем ID из ссылки
        # Например: https://c.lovense-api.com/t2/svgot7de?share_type=103
        parts = self.share_link.split('/')
        if len(parts) >= 5 and parts[3] == 't2':
            self.control_id = parts[4].split('?')[0]
            self.base_url = f"{parts[0]}//{parts[2]}/{parts[3]}/{self.control_id}"
            print(f"[INFO] Share link распознан: {self.control_id}")
        else:
            print(f"[ERROR] Неверный формат share link: {self.share_link}")
            sys.exit(1)

    def calculate_intensity(self, duration):
        """
        Рассчитывает интенсивность на основе длительности нажатия

        Args:
            duration: Длительность нажатия в секундах

        Returns:
            Интенсивность от 0 до 20
        """
        # Линейная интерполяция от 0 до max_intensity
        progress = min(duration / self.max_duration, 1.0)
        intensity = int(self.min_intensity + (self.max_intensity - self.min_intensity) * progress)
        return max(0, min(20, intensity))  # Ограничиваем 0-20

    def send_vibrate_command(self, intensity):
        """
        Отправляет команду вибрации на Lovense

        Попытка нескольких методов для share link
        """
        try:
            # Метод 1: GET запрос с параметрами
            params = {
                'v': intensity,
                't': 10  # длительность в секундах
            }
            response1 = requests.get(self.base_url, params=params, timeout=2)

            if response1.status_code == 200:
                print(f"[OK] Vibrate={intensity} (GET метод)")
                return True

        except Exception as e:
            pass  # Пробуем следующий метод

        try:
            # Метод 2: POST запрос с JSON
            data = {
                "command": "Function",
                "action": f"Vibrate:{intensity}",
                "timeSec": 10,
                "apiVer": 1
            }
            response2 = requests.post(self.base_url, json=data, timeout=2)

            if response2.status_code == 200:
                print(f"[OK] Vibrate={intensity} (POST JSON)")
                return True

        except Exception as e:
            pass

        try:
            # Метод 3: GET с альтернативными параметрами
            response3 = requests.get(
                f"{self.base_url}/Vibrate:{intensity}",
                timeout=2
            )

            if response3.status_code == 200:
                print(f"[OK] Vibrate={intensity} (GET path)")
                return True

        except Exception as e:
            pass

        try:
            # Метод 4: Специфичный формат для share links
            payload = {
                "toy": "all",
                "command": "Vibrate",
                "strength": intensity,
                "time": 10
            }
            response4 = requests.post(f"{self.base_url}/command", json=payload, timeout=2)

            if response4.status_code == 200:
                print(f"[OK] Vibrate={intensity} (Share link command)")
                return True

        except Exception as e:
            pass

        print(f"[WARNING] Не удалось отправить команду (intensity={intensity})")
        print(f"[INFO] Попробуйте проверить share link или используйте LAN API")
        return False

    def update_vibration(self):
        """Постоянно обновляет вибрацию пока кнопка нажата"""
        last_intensity = -1

        while self.running:
            if self.is_pressed:
                with self.lock:
                    duration = time.time() - self.press_start_time
                    intensity = self.calculate_intensity(duration)

                    # Отправляем только если интенсивность изменилась
                    if intensity != last_intensity:
                        self.current_intensity = intensity
                        self.send_vibrate_command(intensity)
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
                    # Кнопка нажата
                    self.is_pressed = True
                    self.press_start_time = time.time()
                    print("\n[PRESSED] Левая кнопка мыши нажата")
                else:
                    # Кнопка отпущена
                    self.is_pressed = False
                    duration = time.time() - self.press_start_time
                    print(f"[RELEASED] Длительность нажатия: {duration:.2f}s")

    def run(self):
        """Запускает контроллер"""
        print("=" * 60)
        print("Lovense Mouse Controller v1.0")
        print("=" * 60)
        print(f"Share Link: {self.share_link}")
        print(f"Control ID: {self.control_id}")
        print(f"Диапазон интенсивности: {self.min_intensity}-{self.max_intensity}")
        print(f"Максимальная длительность: {self.max_duration}s")
        print("-" * 60)
        print("ИНСТРУКЦИЯ:")
        print("1. Нажмите и удерживайте ЛЕВУЮ кнопку мыши")
        print("2. Чем дольше держите, тем сильнее вибрация")
        print("3. Отпустите кнопку для остановки")
        print("4. Нажмите ESC для выхода из программы")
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
            # Останавливаем вибрацию при выходе
            self.send_vibrate_command(0)
            print("[CLEANUP] Вибрация остановлена, программа завершена")


def main():
    """Главная функция"""
    if len(sys.argv) < 2:
        print("Использование: python lovense_mouse_control.py <share_link>")
        print("Пример: python lovense_mouse_control.py 'https://c.lovense-api.com/t2/svgot7de?share_type=103'")
        sys.exit(1)

    share_link = sys.argv[1]

    # Проверка зависимостей
    try:
        import pynput
        import requests
    except ImportError as e:
        print(f"[ERROR] Отсутствует необходимая библиотека: {e}")
        print("\nУстановите зависимости:")
        print("pip install pynput requests")
        sys.exit(1)

    controller = LovenseMouseController(share_link)
    controller.run()


if __name__ == "__main__":
    main()
