#!/usr/bin/env python3
"""
Lovense Mouse Control с веб-визуализацией
Отслеживает нажатие мыши и отображает прогресс на втором мониторе в браузере
"""

import time
import sys
from threading import Thread, Lock
from flask import Flask, render_template_string
from flask_socketio import SocketIO, emit
from pynput import mouse

app = Flask(__name__)
app.config['SECRET_KEY'] = 'mouse-control-secret'
socketio = SocketIO(app, cors_allowed_origins="*")

class MouseWebController:
    def __init__(self):
        """Инициализация контроллера"""
        self.is_pressed = False
        self.press_start_time = 0
        self.current_intensity = 0
        self.lock = Lock()
        self.running = True

        # Настройки
        self.max_duration = 10.0  # Максимальная длительность для достижения 100%
        self.min_intensity = 0    # Минимальная интенсивность (0-20)
        self.max_intensity = 20   # Максимальная интенсивность (0-20)
        self.update_interval = 0.05  # Интервал обновления (50ms для плавности)

    def calculate_intensity(self, duration):
        """Рассчитывает интенсивность на основе длительности нажатия"""
        progress = min(duration / self.max_duration, 1.0)
        intensity = int(self.min_intensity + (self.max_intensity - self.min_intensity) * progress)
        return max(0, min(20, intensity))

    def update_loop(self):
        """Постоянно обновляет состояние и отправляет в веб-интерфейс"""
        last_intensity = -1

        while self.running:
            if self.is_pressed:
                with self.lock:
                    duration = time.time() - self.press_start_time
                    intensity = self.calculate_intensity(duration)

                    if intensity != last_intensity:
                        self.current_intensity = intensity
                        last_intensity = intensity

                        # Отправляем данные в веб-интерфейс
                        percentage = int((intensity / self.max_intensity) * 100)
                        socketio.emit('update', {
                            'intensity': intensity,
                            'percentage': percentage,
                            'duration': round(duration, 1),
                            'is_pressed': True
                        })

                        # Консольный вывод
                        progress = int((intensity / self.max_intensity) * 20)
                        bar = "█" * progress + "░" * (20 - progress)
                        print(f"[{duration:.1f}s] {bar} {intensity}/20 ({percentage}%)")
            else:
                # Сброс когда кнопка отпущена
                if last_intensity != 0:
                    last_intensity = 0

                    # Отправляем сброс в веб-интерфейс
                    socketio.emit('update', {
                        'intensity': 0,
                        'percentage': 0,
                        'duration': 0,
                        'is_pressed': False
                    })

                    print("[RELEASED] Сброс")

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
                    print(f"[RELEASED] Длительность: {duration:.2f}s")

    def start_mouse_listener(self):
        """Запускает слушатель мыши в отдельном потоке"""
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
        """Запускает цикл обновления в отдельном потоке"""
        update_thread = Thread(target=self.update_loop, daemon=True)
        update_thread.start()


# Создаем глобальный экземпляр контроллера
controller = MouseWebController()


# HTML шаблон для веб-интерфейса
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mouse Control Monitor</title>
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
            max-width: 800px;
            padding: 40px;
        }

        h1 {
            font-size: 3em;
            margin-bottom: 20px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }

        .status {
            font-size: 1.5em;
            margin-bottom: 40px;
            opacity: 0.9;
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
            height: 80px;
            margin: 40px 0;
        }

        .slider-track {
            position: absolute;
            width: 100%;
            height: 80px;
            background: rgba(255, 255, 255, 0.2);
            border-radius: 40px;
            overflow: hidden;
        }

        .slider-fill {
            height: 100%;
            background: linear-gradient(90deg, #00ff88 0%, #00ccff 50%, #ff00ff 100%);
            border-radius: 40px;
            transition: width 0.05s ease-out;
            box-shadow: 0 0 20px rgba(0, 255, 136, 0.5);
        }

        .slider-thumb {
            position: absolute;
            top: 50%;
            transform: translate(-50%, -50%);
            width: 100px;
            height: 100px;
            background: white;
            border-radius: 50%;
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
            transition: left 0.05s ease-out;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.5em;
            font-weight: bold;
            color: #667eea;
        }

        .info-panel {
            display: flex;
            justify-content: space-around;
            margin-top: 40px;
            gap: 20px;
        }

        .info-box {
            flex: 1;
            background: rgba(255, 255, 255, 0.1);
            padding: 20px;
            border-radius: 15px;
            backdrop-filter: blur(10px);
        }

        .info-label {
            font-size: 0.9em;
            opacity: 0.8;
            margin-bottom: 10px;
        }

        .info-value {
            font-size: 2em;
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
    </style>
</head>
<body>
    <div class="container">
        <h1>🖱️ Mouse Control Monitor</h1>
        <div class="status">
            Статус: <span id="status">Ожидание</span>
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

        socket.on('connect', function() {
            console.log('Подключено к серверу');
            statusEl.textContent = 'Подключено';
        });

        socket.on('disconnect', function() {
            console.log('Отключено от сервера');
            statusEl.textContent = 'Отключено';
            indicator.classList.remove('active');
        });

        socket.on('update', function(data) {
            const percentage = data.percentage;
            const intensity = data.intensity;
            const duration = data.duration;
            const isPressed = data.is_pressed;

            // Обновляем ползунок
            sliderFill.style.width = percentage + '%';
            sliderThumb.style.left = percentage + '%';
            thumbValue.textContent = percentage + '%';

            // Обновляем информацию
            intensityEl.textContent = intensity + '/20';
            percentageEl.textContent = percentage + '%';
            durationEl.textContent = duration.toFixed(1);

            // Обновляем статус
            if (isPressed) {
                statusEl.textContent = 'Нажата';
                indicator.classList.add('active');
                sliderThumb.classList.add('active');
            } else {
                statusEl.textContent = 'Ожидание';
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
    """Главная страница с визуализацией"""
    return render_template_string(HTML_TEMPLATE)


@socketio.on('connect')
def handle_connect():
    """Обработка подключения клиента"""
    print('[WEB] Клиент подключился')
    emit('update', {
        'intensity': controller.current_intensity,
        'percentage': int((controller.current_intensity / controller.max_intensity) * 100),
        'duration': 0,
        'is_pressed': controller.is_pressed
    })


@socketio.on('disconnect')
def handle_disconnect():
    """Обработка отключения клиента"""
    print('[WEB] Клиент отключился')


def main():
    """Главная функция"""
    print("=" * 70)
    print("🖱️  Lovense Mouse Control - Веб-визуализация")
    print("=" * 70)
    print(f"Диапазон интенсивности: {controller.min_intensity}-{controller.max_intensity}")
    print(f"Максимальная длительность: {controller.max_duration}s")
    print("-" * 70)
    print("ИНСТРУКЦИЯ:")
    print("1. Откройте в браузере: http://localhost:5000")
    print("2. Перетащите окно браузера на второй монитор (F11 для полноэкранного режима)")
    print("3. Нажмите и удерживайте ЛЕВУЮ кнопку мыши")
    print("4. Наблюдайте как ползунок двигается на втором мониторе!")
    print("5. Нажмите Ctrl+C для выхода")
    print("-" * 70)

    # Проверка зависимостей
    try:
        import flask
        import flask_socketio
        import pynput
    except ImportError as e:
        print(f"[ERROR] Отсутствует необходимая библиотека: {e}")
        print("\nУстановите зависимости:")
        print("pip install flask flask-socketio pynput")
        sys.exit(1)

    # Запускаем компоненты
    controller.start_update_loop()
    controller.start_mouse_listener()

    print("\n[OK] Сервер запускается на http://localhost:5000")
    print("[OK] Откройте эту ссылку в браузере на втором мониторе!\n")

    # Запускаем веб-сервер
    try:
        socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)
    except KeyboardInterrupt:
        print("\n[EXIT] Программа остановлена пользователем")
    finally:
        controller.running = False
        print("[CLEANUP] Программа завершена")


if __name__ == "__main__":
    main()
