#!/usr/bin/env python3
"""
Тестовый скрипт для проверки share link Lovense
Отправляет тестовую команду вибрации
"""

import requests
import sys
import time

def test_share_link(share_link):
    """Тестирует различные методы отправки команд на share link"""

    print("=" * 60)
    print("Lovense Share Link Tester")
    print("=" * 60)
    print(f"Share Link: {share_link}\n")

    # Парсим share link
    parts = share_link.split('/')
    if len(parts) >= 5 and parts[3] == 't2':
        control_id = parts[4].split('?')[0]
        base_url = f"{parts[0]}//{parts[2]}/{parts[3]}/{control_id}"
        print(f"Control ID: {control_id}")
        print(f"Base URL: {base_url}\n")
    else:
        print("[ERROR] Неверный формат share link")
        return

    test_intensity = 10  # Средняя интенсивность для теста

    print(f"Тестируем отправку команды Vibrate:{test_intensity}\n")
    print("-" * 60)

    # Метод 1: GET с параметрами
    print("\n[Метод 1] GET запрос с параметрами v и t")
    try:
        params = {'v': test_intensity, 't': 5}
        response = requests.get(base_url, params=params, timeout=5)
        print(f"  URL: {response.url}")
        print(f"  Status: {response.status_code}")
        print(f"  Response: {response.text[:200]}")
        if response.status_code == 200:
            print("  ✓ Метод 1 РАБОТАЕТ!")
            return True
    except Exception as e:
        print(f"  ✗ Ошибка: {e}")

    # Метод 2: POST с JSON
    print("\n[Метод 2] POST запрос с JSON (Standard API формат)")
    try:
        data = {
            "command": "Function",
            "action": f"Vibrate:{test_intensity}",
            "timeSec": 5,
            "apiVer": 1
        }
        response = requests.post(base_url, json=data, timeout=5)
        print(f"  URL: {response.url}")
        print(f"  Status: {response.status_code}")
        print(f"  Response: {response.text[:200]}")
        if response.status_code == 200:
            print("  ✓ Метод 2 РАБОТАЕТ!")
            return True
    except Exception as e:
        print(f"  ✗ Ошибка: {e}")

    # Метод 3: GET с path
    print("\n[Метод 3] GET запрос с командой в пути")
    try:
        url = f"{base_url}/Vibrate:{test_intensity}"
        response = requests.get(url, timeout=5)
        print(f"  URL: {response.url}")
        print(f"  Status: {response.status_code}")
        print(f"  Response: {response.text[:200]}")
        if response.status_code == 200:
            print("  ✓ Метод 3 РАБОТАЕТ!")
            return True
    except Exception as e:
        print(f"  ✗ Ошибка: {e}")

    # Метод 4: POST с альтернативным форматом
    print("\n[Метод 4] POST с альтернативным JSON форматом")
    try:
        payload = {
            "toy": "all",
            "command": "Vibrate",
            "strength": test_intensity,
            "time": 5
        }
        response = requests.post(f"{base_url}/command", json=payload, timeout=5)
        print(f"  URL: {response.url}")
        print(f"  Status: {response.status_code}")
        print(f"  Response: {response.text[:200]}")
        if response.status_code == 200:
            print("  ✓ Метод 4 РАБОТАЕТ!")
            return True
    except Exception as e:
        print(f"  ✗ Ошибка: {e}")

    # Метод 5: Простой GET запрос
    print("\n[Метод 5] Простой GET запрос без параметров")
    try:
        response = requests.get(base_url, timeout=5)
        print(f"  URL: {response.url}")
        print(f"  Status: {response.status_code}")
        print(f"  Response: {response.text[:500]}")
        print("\n  (Проверьте Response - может содержать инструкции по API)")
    except Exception as e:
        print(f"  ✗ Ошибка: {e}")

    # Метод 6: POST с form-data
    print("\n[Метод 6] POST с form-data")
    try:
        data = {
            'v': test_intensity,
            't': 5,
            'toy': 'all'
        }
        response = requests.post(base_url, data=data, timeout=5)
        print(f"  URL: {response.url}")
        print(f"  Status: {response.status_code}")
        print(f"  Response: {response.text[:200]}")
        if response.status_code == 200:
            print("  ✓ Метод 6 РАБОТАЕТ!")
            return True
    except Exception as e:
        print(f"  ✗ Ошибка: {e}")

    print("\n" + "=" * 60)
    print("РЕЗУЛЬТАТ ТЕСТИРОВАНИЯ")
    print("=" * 60)
    print("Ни один из методов не вернул успешный ответ.")
    print("\nВозможные причины:")
    print("1. Share link неактивна или устарела")
    print("2. Игрушка не подключена к Lovense Remote")
    print("3. Требуется авторизация или специальный токен")
    print("4. Share links не поддерживают прямое HTTP управление")
    print("\nРекомендации:")
    print("1. Проверьте, что игрушка подключена в Lovense Remote")
    print("2. Убедитесь, что share link активна (откройте в браузере)")
    print("3. Попробуйте использовать Lovense LAN API вместо share link")
    print("\nДокументация: https://github.com/lovense/Standard_solutions")

    return False


def main():
    if len(sys.argv) < 2:
        print("Использование: python test_share_link.py <share_link>")
        print("Пример: python test_share_link.py 'https://c.lovense-api.com/t2/svgot7de?share_type=103'")
        sys.exit(1)

    share_link = sys.argv[1]
    test_share_link(share_link)


if __name__ == "__main__":
    main()
