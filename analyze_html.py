from bs4 import BeautifulSoup
import os


def analyze_html_structure():
    """Анализирует структуру HTML для отладки"""
    html_file = 'data/html/debug_page.html'

    if not os.path.exists(html_file):
        print("❌ HTML файл не найден")
        return

    with open(html_file, 'r', encoding='utf-8') as f:
        html_content = f.read()

    soup = BeautifulSoup(html_content, 'html.parser')

    print("=== АНАЛИЗ СТРУКТУры HTML ===")

    # 1. Ищем все заголовки лиг
    print("\n1. ЗАГОЛОВКИ ЛИГ:")
    headers = soup.find_all('div', class_='table-component-text--Tjj3g')
    for i, header in enumerate(headers[:10]):  # Первые 10
        print(f"   {i + 1}. {header.get_text(strip=True)}")

    # 2. Ищем все события
    print("\n2. ВСЕ НАЙДЕННЫЕ СОБЫТИЯ:")
    events = soup.find_all('a', class_='sport-event__name--YAs00')
    for i, event in enumerate(events[:10]):
        print(f"   {i + 1}. {event.get_text(strip=True)}")
        print(f"      Ссылка: {event.get('href', 'Нет ссылки')}")

    # 3. Ищем котировки
    print("\n3. КОТИРОВКИ:")
    odds = soup.find_all('span', class_='value--OUKql')
    for i, odd in enumerate(odds[:15]):
        print(f"   {i + 1}. {odd.get_text(strip=True)}")

    # 4. Ищем контейнеры событий
    print("\n4. КОНТЕЙНЕРЫ СОБЫТИЙ:")
    event_containers = soup.find_all('div', class_=lambda x: x and 'table-row' in str(x))
    print(f"   Найдено контейнеров: {len(event_containers)}")

    # 5. Ищем целевые лиги
    target_leagues = ['Англия. Премьер-Лига', 'Испания. Примера Дивизион']
    print(f"\n5. ПОИСК ЦЕЛЕВЫХ ЛИГ: {target_leagues}")
    for league in target_leagues:
        found = any(league in header.get_text() for header in headers)
        print(f"   {league}: {'НАЙДЕНА' if found else 'НЕ НАЙДЕНА'}")


if __name__ == "__main__":
    analyze_html_structure()