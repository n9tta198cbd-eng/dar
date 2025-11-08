# Быстрый старт

## Что вы получили

3 Python скрипта для управления Lovense Domi через нажатие мыши:

1. **lovense_mouse_control.py** - Работает через Share Link (экспериментально)
2. **lovense_mouse_lan.py** - Работает через Lovense Connect (надежно)
3. **test_share_link.py** - Тестирует ваш Share Link

## Установка за 2 минуты

### Шаг 1: Установите зависимости

```bash
pip install -r requirements.txt
```

### Шаг 2: Выберите метод подключения

#### Вариант А: Share Link (проще, но может не работать)

```bash
python lovense_mouse_control.py "https://c.lovense-api.com/t2/svgot7de?share_type=103"
```

Замените ссылку на вашу!

#### Вариант Б: LAN API (надежнее, требует Lovense Connect)

1. Скачайте [Lovense Connect](https://www.lovense.com/connect)
2. Запустите и включите Game Mode
3. Запустите скрипт:

```bash
python lovense_mouse_lan.py
```

## Как использовать

1. Запустите один из скриптов
2. **Нажмите и держите** левую кнопку мыши
3. Вибрация будет усиливаться чем дольше держите
4. **Отпустите** для остановки
5. **Ctrl+C** для выхода

## Тестирование Share Link

Проверьте работает ли ваш share link:

```bash
python test_share_link.py "https://c.lovense-api.com/t2/svgot7de?share_type=103"
```

Скрипт попробует разные методы отправки команд и покажет что работает.

## Настройки

Откройте `lovense_mouse_control.py` или `lovense_mouse_lan.py` и измените:

```python
self.max_duration = 10.0      # Время до максимума (секунды)
self.max_intensity = 20       # Максимальная мощность (0-20)
self.update_interval = 0.1    # Частота обновления
```

## Проблемы?

### Share Link не работает

Попробуйте **LAN API** версию (`lovense_mouse_lan.py`)

### "ModuleNotFoundError"

```bash
pip install pynput requests
```

### Нет игрушек (LAN версия)

1. Убедитесь что Lovense Connect запущен
2. Включите Game Mode в настройках
3. Подключите игрушку в приложении

## Что дальше?

Читайте полную документацию в `README.md`
