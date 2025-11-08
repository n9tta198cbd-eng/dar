# Lovense Mouse Control

Программа для управления Lovense Domi через отслеживание нажатия левой кнопки мыши.

## Описание

Чем дольше вы удерживаете левую кнопку мыши, тем сильнее вибрация игрушки Lovense Domi.

- **Диапазон вибрации**: 0-20 (Lovense стандарт)
- **Максимальная длительность**: 10 секунд (настраивается)
- **Обновление**: каждые 0.1 секунды

## Установка

### 1. Установите Python 3.7+

Убедитесь, что у вас установлен Python 3.7 или новее:

```bash
python3 --version
```

### 2. Установите зависимости

```bash
pip install -r requirements.txt
```

Или вручную:

```bash
pip install pynput requests
```

## Использование

### Базовое использование

```bash
python lovense_mouse_control.py "https://c.lovense-api.com/t2/svgot7de?share_type=103"
```

Замените ссылку на вашу собственную share link от Lovense.

### Как получить share link

1. Откройте приложение **Lovense Remote** на телефоне
2. Подключите вашу игрушку Lovense Domi
3. Перейдите в раздел **Discover** → **Long Distance**
4. Создайте **Control Link** (ссылку для управления)
5. Скопируйте ссылку формата `https://c.lovense-api.com/t2/xxxxx?share_type=103`

## Инструкция по работе

1. Запустите программу с вашей share link
2. **Нажмите и удерживайте** левую кнопку мыши
3. Вибрация будет усиливаться по мере удержания (0% → 100% за 10 секунд)
4. **Отпустите** кнопку мыши для остановки вибрации
5. Нажмите **Ctrl+C** для выхода из программы

## Настройки

Вы можете настроить параметры в классе `LovenseMouseController`:

```python
self.max_duration = 10.0      # Время до максимальной вибрации (секунды)
self.min_intensity = 0        # Минимальная интенсивность (0-20)
self.max_intensity = 20       # Максимальная интенсивность (0-20)
self.update_interval = 0.1    # Частота обновления (секунды)
```

## Важные замечания

### О Share Links

⚠️ **ВАЖНО**: Официальная документация по прямому HTTP управлению через share links (`c.lovense-api.com/t2/...`) ограничена.

Программа пробует несколько методов отправки команд:
- GET запросы с параметрами
- POST запросы с JSON
- Альтернативные форматы команд

Если ни один метод не работает, рассмотрите альтернативные варианты:

### Альтернатива: LAN API

Если share link не работает, используйте **Lovense LAN API**:

1. Установите **Lovense Connect** на ПК
2. Включите **Game Mode** в настройках
3. Используйте локальное управление через `http://127.0.0.1:20010`

См. документацию: https://github.com/lovense/Standard_solutions

## Возможные проблемы

### Программа не может отправить команды

Возможные причины:
- Share link неактивна или устарела
- Игрушка не подключена к Lovense Remote
- Сетевые проблемы

**Решение**: Проверьте подключение игрушки в приложении Lovense Remote

### Ошибка импорта модулей

```
ModuleNotFoundError: No module named 'pynput'
```

**Решение**: Установите зависимости:
```bash
pip install pynput requests
```

### Проблемы с правами доступа (Linux)

На некоторых Linux системах могут потребоваться права для отслеживания мыши:

```bash
sudo python lovense_mouse_control.py "your_share_link"
```

## Технические детали

### Архитектура

- **Mouse Listener**: Использует `pynput.mouse` для отслеживания нажатий
- **Threading**: Отдельный поток для обновления вибрации
- **HTTP Requests**: Библиотека `requests` для API вызовов

### Формула расчета интенсивности

```python
progress = min(duration / max_duration, 1.0)
intensity = int(min_intensity + (max_intensity - min_intensity) * progress)
intensity = max(0, min(20, intensity))  # Ограничение 0-20
```

## Лицензия

MIT License

## Отказ от ответственности

Эта программа создана в образовательных целях. Используйте на свой риск.
Автор не несет ответственности за любые проблемы при использовании.

## Ссылки

- [Lovense Developer Dashboard](https://www.lovense.com/user/developer/info)
- [Lovense GitHub](https://github.com/lovense)
- [Lovense Standard API](https://github.com/lovense/Standard_solutions)
