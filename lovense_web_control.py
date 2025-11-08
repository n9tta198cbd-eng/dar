#!/usr/bin/env python3
"""
Lovense Mouse Control с веб-визуализацией (LAN API)
Отслеживает нажатие мыши, управляет Lovense и показывает прогресс в браузере
"""

import time
import sys
import requests
from threading import Thread, Lock
from flask import Flask, render_template_string
from flask_socketio import SocketIO, emit
from pynput import mouse

app = Flask(__name__)
app.config['SECRET_KEY'] = 'lovense-web-control'
socketio = SocketIO(app, cors_allowed_origins="*")


class LovenseWebController:
    def __init__(self, lan_ip="127.0.0.1", lan_port=20010):
        """Инициализация контроллера"""
        self.lan_url = f"https://{lan_ip}:{lan_port}/command"
        self.is_pressed = False
        self.press_start_time = 0
        self.current_intensity = 0
        self.lock = Lock()
        self.running = True
        self.toys = []

        # Настройки
        self.max_duration = 10.0
        self.min_intensity = 0
        self.max_intensity = 20
        self.update_interval = 0.05

    def get_toys(self):
        """Получает список подключенных игрушек"""
        try:
            response = requests.post(
                self.lan_url,
                json={"command": "GetToys"},
                verify=False,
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
                    print(f"[WARNING] Игрушки не найдены")
                    return False
            return False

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
            return False

        try:
            for toy_id in self.toys:
                data = {
                    "command": "Function",
                    "action": f"Vibrate:{intensity}",
                    "timeSec": 1,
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
            return False

    def update_loop(self):
        """Постоянно обновляет состояние"""
        last_intensity = -1

        while self.running:
            if self.is_pressed:
                with self.lock:
                    duration = time.time() - self.press_start_time
                    intensity = self.calculate_intensity(duration)

                    if intensity != last_intensity:
                        self.current_intensity = intensity
                        last_intensity = intensity

                        # Отправляем команду на Lovense
                        if self.toys:
                            self.send_vibrate_command(intensity)

                        # Отправляем данные в веб-интерфейс
                        percentage = int((intensity / self.max_intensity) * 100)
                        socketio.emit('update', {
                            'intensity': intensity,
                            'percentage': percentage,
                            'duration': round(duration, 1),
                            'is_pressed': True,
                            'has_toys': len(self.toys) > 0
                        })

                        # Консольный вывод
                        progress = int((intensity / self.max_intensity) * 20)
                        bar = "█" * progress + "░" * (20 - progress)
                        status = "[LOVENSE]" if self.toys else "[NO TOYS]"
                        print(f"{status} [{duration:.1f}s] {bar} {intensity}/20 ({percentage}%)")
            else:
                if last_intensity != 0:
                    last_intensity = 0

                    # Останавливаем вибрацию
                    if self.toys:
                        self.send_vibrate_command(0)

                    # Отправляем сброс в веб-интерфейс
                    socketio.emit('update', {
                        'intensity': 0,
                        'percentage': 0,
                        'duration': 0,
                        'is_pressed': False,
                        'has_toys': len(self.toys) > 0
                    })

                    print("[RELEASED] Сброс")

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
                    print(f"[RELEASED] Длительность: {duration:.2f}s")

    def start_mouse_listener(self):
        """Запускает слушатель мыши"""
        def listen():
            try:
                with mouse.Listener(on_click=self.on_click) as listener:
                    print("[OK] Слушатель мыши активен!")
                    listener.join()
            except Exception as e:
                print(f"[ERROR] Ошибка слушателя мыши: {e}")

        mouse_thread = Thread(target=listen, daemon=True)
        mouse_thread.start()

    def start_update_loop(self):
        """Запускает цикл обновления"""
        update_thread = Thread(target=self.update_loop, daemon=True)
        update_thread.start()


# Создаем глобальный экземпляр контроллера
controller = None


# HTML шаблон
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Lovense Mouse Control</title>
    <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            color: white;
        }

        .container {
            text-align: center;
            width: 90%;
            max-width: 900px;
            padding: 40px;
        }

        h1 {
            font-size: 3.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }

        .subtitle {
            font-size: 1.2em;
            opacity: 0.8;
            margin-bottom: 30px;
        }

        .status {
            font-size: 1.5em;
            margin-bottom: 40px;
            opacity: 0.9;
        }

        .status-badge {
            display: inline-block;
            padding: 8px 20px;
            background: rgba(255,255,255,0.2);
            border-radius: 20px;
            margin: 5px;
            font-size: 0.9em;
        }

        .status-badge.active {
            background: rgba(0,255,136,0.3);
            box-shadow: 0 0 15px rgba(0,255,136,0.5);
        }

        .slider-container {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
            border-radius: 20px;
            padding: 60px 40px;
            box-shadow: 0 8px 32px rgba(0,0,0,0.2);
        }

        .slider-wrapper {
            position: relative;
            width: 100%;
            height: 100px;
            margin: 40px 0;
        }

        .slider-track {
            position: absolute;
            width: 100%;
            height: 100px;
            background: rgba(255, 255, 255, 0.2);
            border-radius: 50px;
            overflow: hidden;
        }

        .slider-fill {
            height: 100%;
            background: linear-gradient(90deg, #00ff88 0%, #00ccff 50%, #ff00ff 100%);
            border-radius: 50px;
            transition: width 0.05s ease-out;
            box-shadow: 0 0 30px rgba(0, 255, 136, 0.5);
        }

        .slider-thumb {
            position: absolute;
            top: 50%;
            transform: translate(-50%, -50%);
            width: 120px;
            height: 120px;
            background: white;
            border-radius: 50%;
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
            transition: left 0.05s ease-out;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 2em;
            font-weight: bold;
            color: #667eea;
        }

        .info-panel {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-top: 40px;
        }

        .info-box {
            background: rgba(255, 255, 255, 0.1);
            padding: 25px;
            border-radius: 15px;
            backdrop-filter: blur(10px);
        }

        .info-label {
            font-size: 1em;
            opacity: 0.8;
            margin-bottom: 10px;
        }

        .info-value {
            font-size: 2.5em;
            font-weight: bold;
        }

        .pressed-indicator {
            display: inline-block;
            width: 20px;
            height: 20px;
            border-radius: 50%;
            background: #ff4444;
            margin-left: 10px;
            transition: background 0.2s;
        }

        .pressed-indicator.active {
            background: #00ff88;
            box-shadow: 0 0 20px #00ff88;
        }

        @keyframes pulse {
            0%, 100% { transform: translate(-50%, -50%) scale(1); }
            50% { transform: translate(-50%, -50%) scale(1.1); }
        }

        .slider-thumb.active {
            animation: pulse 0.5s infinite;
        }

        .footer {
            margin-top: 30px;
            font-size: 0.9em;
            opacity: 0.7;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎮 Lovense Control</h1>
        <div class="subtitle">Mouse Control + Web Visualization</div>

        <div class="status">
            <span class="status-badge" id="connectionBadge">
                <span id="status">Подключение...</span>
            </span>
            <span class="status-badge" id="lovenseBadge">
                <span id="lovenseStatus">❌ Lovense</span>
            </span>
            <span class="pressed-indicator" id="indicator"></span>
        </div>

        <div class="slider-container">
            <div class="slider-wrapper">
                <div class="slider-track">
                    <div class="slider-fill" id="sliderFill" style="width: 0%"></div>
                </div>
                <div class="slider-thumb" id="sliderThumb" style="left: 0%">
                    <span id="thumbValue">0%</span>
                </div>
            </div>

            <div class="info-panel">
                <div class="info-box">
                    <div class="info-label">Интенсивность</div>
                    <div class="info-value" id="intensity">0/20</div>
                </div>
                <div class="info-box">
                    <div class="info-label">Процент</div>
                    <div class="info-value" id="percentage">0%</div>
                </div>
                <div class="info-box">
                    <div class="info-label">Время (сек)</div>
                    <div class="info-value" id="duration">0.0</div>
                </div>
            </div>
        </div>

        <div class="footer">
            💡 Нажмите и удерживайте левую кнопку мыши для управления
        </div>
    </div>

    <script>
        const socket = io();

        const sliderFill = document.getElementById('sliderFill');
        const sliderThumb = document.getElementById('sliderThumb');
        const thumbValue = document.getElementById('thumbValue');
        const intensityEl = document.getElementById('intensity');
        const percentageEl = document.getElementById('percentage');
        const durationEl = document.getElementById('duration');
        const statusEl = document.getElementById('status');
        const indicator = document.getElementById('indicator');
        const connectionBadge = document.getElementById('connectionBadge');
        const lovenseBadge = document.getElementById('lovenseBadge');
        const lovenseStatus = document.getElementById('lovenseStatus');

        socket.on('connect', function() {
            console.log('Подключено к серверу');
            statusEl.textContent = '✅ Подключено';
            connectionBadge.classList.add('active');
        });

        socket.on('disconnect', function() {
            console.log('Отключено от сервера');
            statusEl.textContent = '❌ Отключено';
            connectionBadge.classList.remove('active');
            indicator.classList.remove('active');
        });

        socket.on('update', function(data) {
            const percentage = data.percentage;
            const intensity = data.intensity;
            const duration = data.duration;
            const isPressed = data.is_pressed;
            const hasToys = data.has_toys;

            // Обновляем статус Lovense
            if (hasToys) {
                lovenseStatus.textContent = '✅ Lovense';
                lovenseBadge.classList.add('active');
            } else {
                lovenseStatus.textContent = '❌ Lovense';
                lovenseBadge.classList.remove('active');
            }

            // Обновляем ползунок
            sliderFill.style.width = percentage + '%';
            sliderThumb.style.left = percentage + '%';
            thumbValue.textContent = percentage + '%';

            // Обновляем информацию
            intensityEl.textContent = intensity + '/20';
            percentageEl.textContent = percentage + '%';
            durationEl.textContent = duration.toFixed(1);

            // Обновляем статус нажатия
            if (isPressed) {
                indicator.classList.add('active');
                sliderThumb.classList.add('active');
            } else {
                indicator.classList.remove('active');
                sliderThumb.classList.remove('active');
            }
        });
    </script>
</body>
</html>
"""


@app.route('/')
def index():
    """Главная страница"""
    return render_template_string(HTML_TEMPLATE)


@socketio.on('connect')
def handle_connect():
    """Обработка подключения клиента"""
    print('[WEB] Клиент подключился')
    emit('update', {
        'intensity': controller.current_intensity,
        'percentage': int((controller.current_intensity / controller.max_intensity) * 100),
        'duration': 0,
        'is_pressed': controller.is_pressed,
        'has_toys': len(controller.toys) > 0
    })


@socketio.on('disconnect')
def handle_disconnect():
    """Обработка отключения клиента"""
    print('[WEB] Клиент отключился')


def main():
    """Главная функция"""
    global controller

    # Параметры LAN API
    lan_ip = "127.0.0.1"
    lan_port = 20010

    if len(sys.argv) >= 2:
        lan_ip = sys.argv[1]
    if len(sys.argv) >= 3:
        lan_port = int(sys.argv[2])

    print("=" * 70)
    print("🎮 Lovense Mouse Control - Веб-визуализация + LAN API")
    print("=" * 70)
    print(f"LAN API: https://{lan_ip}:{lan_port}")
    print("-" * 70)

    # Проверка зависимостей
    try:
        import flask
        import flask_socketio
        import pynput
        import requests
        import urllib3
    except ImportError as e:
        print(f"[ERROR] Отсутствует необходимая библиотека: {e}")
        print("\nУстановите зависимости:")
        print("pip install flask flask-socketio pynput requests urllib3")
        sys.exit(1)

    # Отключаем предупреждения SSL
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    # Создаем контроллер
    controller = LovenseWebController(lan_ip, lan_port)

    # Проверяем подключение к Lovense
    print("\nПоиск подключенных Lovense устройств...")
    controller.get_toys()

    if not controller.toys:
        print("\n[WARNING] Lovense устройства не найдены!")
        print("Программа будет работать только с веб-визуализацией.")
        print("\nДля подключения Lovense:")
        print("1. Запустите Lovense Connect")
        print("2. Включите Game Mode в настройках")
        print("3. Подключите устройство")
        print("")

        response = input("Продолжить без Lovense? (y/n): ")
        if response.lower() != 'y':
            sys.exit(0)

    print("-" * 70)
    print("ИНСТРУКЦИЯ:")
    print("1. Откройте в браузере: http://localhost:5000")
    print("2. Перетащите окно браузера на второй монитор")
    print("3. Нажмите F11 для полноэкранного режима")
    print("4. Нажмите и удерживайте ЛЕВУЮ кнопку мыши")
    print("5. Наблюдайте визуализацию на втором мониторе!")
    if controller.toys:
        print("6. Lovense устройство будет управляться автоматически")
    print("\nНажмите Ctrl+C для выхода")
    print("-" * 70)

    # Запускаем компоненты
    controller.start_update_loop()
    controller.start_mouse_listener()

    print(f"\n[OK] Веб-сервер: http://localhost:5000")
    print("[OK] Откройте эту ссылку в браузере на втором мониторе!\n")

    # Запускаем веб-сервер
    try:
        socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)
    except KeyboardInterrupt:
        print("\n[EXIT] Программа остановлена пользователем")
    finally:
        controller.running = False
        if controller.toys:
            controller.send_vibrate_command(0)
        print("[CLEANUP] Программа завершена")


if __name__ == "__main__":
    main()
