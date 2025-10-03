import os
import sys
from datetime import datetime
import glob

# Добавляем src в путь для импортов
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from parser import FonBetFootballParser
from config import CONFIG


def show_saved_files():
    """Показывает все сохраненные файлы"""
    print("\n💾 Сохраненные файлы:")

    # JSON файлы
    json_files = glob.glob('data/json/*.json')
    if json_files:
        print("📄 JSON файлы:")
        for file in sorted(json_files)[-3:]:  # Последние 3 файла
            size = os.path.getsize(file)
            print(f"  {os.path.basename(file)} ({size} bytes)")

    # CSV файлы
    csv_files = glob.glob('data/csv/*.csv')
    if csv_files:
        print("📊 CSV файлы:")
        for file in sorted(csv_files)[-3:]:
            size = os.path.getsize(file)
            print(f"  {os.path.basename(file)} ({size} bytes)")


def main():
    """Основная функция запуска парсера"""
    print("=== FonBet Football Parser ===")
    print("Настройка парсера...")

    parser = None
    try:
        # Создаем парсер
        parser = FonBetFootballParser(CONFIG)

        print("Запуск парсинга...")
        events = parser.parse_all_events()

        if events:
            print(f"✅ Успешно получено {len(events)} уникальных событий")

            # Сохраняем в разные форматы
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

            if 'json' in CONFIG.get('output_formats', []):
                json_filename = f"data/json/football_events_{timestamp}.json"
                parser.save_to_json(events, json_filename)

            if 'csv' in CONFIG.get('output_formats', []):
                csv_filename = f"data/csv/football_events_{timestamp}.csv"
                parser.save_to_csv(events, csv_filename)

            # Вывод статистики
            print("\n📊 Статистика:")
            leagues = {}
            for event in events:
                league = event['league']
                leagues[league] = leagues.get(league, 0) + 1

            for league, count in leagues.items():
                print(f"  {league}: {count} событий")

            # Вывод первых 3 событий для примера
            print("\n🎯 Примеры событий:")
            for i, event in enumerate(events[:3]):
                print(f"  {i + 1}. {event['match']}")
                if 'odds' in event:
                    print(
                        f"     Основные: П1={event['odds'].get('П1', 'N/A')} X={event['odds'].get('X', 'N/A')} П2={event['odds'].get('П2', 'N/A')}")

            # Показываем сохраненные файлы
            show_saved_files()

        else:
            print("❌ Не удалось получить события")

    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()

    finally:
        if parser:
            parser.close()
        print("\n🏁 Парсер завершил работу")


if __name__ == "__main__":
    main()