from selenium import webdriver
from bs4 import BeautifulSoup
import time
import json
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service


def test_parser():
    """Простой тестовый парсер для анализа структуры"""
    print("🚀 Запуск тестового парсера...")

    # Настройка драйвера
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service)

    try:
        driver.get('https://fon.bet/sports/football')
        print("⏳ Ожидание загрузки страницы...")
        time.sleep(8)

        # Сохраняем HTML для отладки
        with open('data/html/debug_page.html', 'w', encoding='utf-8') as f:
            f.write(driver.page_source)
        print("💾 HTML страницы сохранен в data/html/debug_page.html")

        # Анализ структуры
        soup = BeautifulSoup(driver.page_source, 'html.parser')

        # Поиск всех элементов с котировками
        odds_elements = soup.find_all('span', class_=lambda x: x and 'value' in str(x))
        print(f"🎯 Найдено элементов с котировками: {len(odds_elements)}")

        # Поиск заголовков лиг
        league_elements = soup.find_all('div', class_=lambda x: x and 'table-component-text' in str(x))
        print(f"🏆 Найдено заголовков: {len(league_elements)}")

        # Вывод первых 10 заголовков
        print("\n📋 Заголовки лиг:")
        for i, league in enumerate(league_elements[:10]):
            text = league.get_text(strip=True)
            print(f"  {i + 1}. {text}")

        # Вывод первых 10 котировок
        print(f"\n📈 Котировки:")
        for i, odd in enumerate(odds_elements[:10]):
            print(f"  {i + 1}. {odd.get_text(strip=True)}")

        print("\n✅ Тест завершен успешно!")

    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
    finally:
        driver.quit()


if __name__ == "__main__":
    test_parser()