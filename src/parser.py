import json
import csv
import time
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import os
from datetime import datetime
import pickle
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service


class FonBetFootballParser:
    def __init__(self, config):
        self.config = config
        self.setup_logging()
        self.setup_directories()
        self.setup_driver()
        self.cache_file = 'data/cache/fonbet_cache.pkl'
        self.target_leagues = config.get('target_leagues', ['Англия. Премьер-Лига', 'Испания. Примера Дивизион'])

    def setup_logging(self):
        """Настройка логирования"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('logs/parser.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

    def setup_directories(self):
        """Создание необходимых директорий"""
        directories = ['data/cache', 'data/json', 'data/csv', 'data/html', 'logs']
        for directory in directories:
            os.makedirs(directory, exist_ok=True)

    def setup_driver(self):
        """Настройка WebDriver с webdriver-manager"""
        options = webdriver.ChromeOptions()

        if self.config.get('headless', False):  # Временно отключаем headless для отладки
            options.add_argument('--headless')

        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        options.add_argument('--window-size=1920,1080')

        # Автоматическая установка драйвера
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)

        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        self.logger.info("WebDriver успешно настроен")

    def load_cache(self):
        """Загрузка кэша из файла"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'rb') as f:
                    cache_data = pickle.load(f)
                    self.logger.info(f"Кэш загружен, ключи: {list(cache_data.keys())}")
                    return cache_data
            except Exception as e:
                self.logger.warning(f"Ошибка загрузки кэша: {e}")
                return {}
        return {}

    def save_cache(self, cache):
        """Сохранение кэша в файл"""
        try:
            with open(self.cache_file, 'wb') as f:
                pickle.dump(cache, f)
            self.logger.info(f"Кэш сохранен, ключи: {list(cache.keys())}")
        except Exception as e:
            self.logger.error(f"Ошибка сохранения кэша: {e}")

    def navigate_to_football(self):
        """Переход в раздел футбола"""
        self.logger.info("Переход в раздел футбола...")

        try:
            # Прямой переход на футбол
            self.driver.get('https://fon.bet/sports/football')

            # Ждем загрузки контента
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )

            time.sleep(8)  # Увеличиваем время ожидания для полной загрузки
            self.logger.info("Успешный переход в раздел футбола")
            return True

        except Exception as e:
            self.logger.error(f"Ошибка перехода в футбол: {e}")
            return False

    def expand_all_leagues(self):
        """Раскрытие всех лиг для доступа к событиям"""
        self.logger.info("Раскрытие списка лиг...")

        try:
            # Ждем немного перед раскрытием
            time.sleep(3)

            # Ищем все кнопки раскрытия по различным классам
            expand_selectors = [
                "//div[contains(@class, 'expander')]",
                "//div[contains(@class, 'chevron')]",
                "//*[contains(@class, 'filter-component-expander')]",
                "//*[contains(@class, 'table-component-expander')]"
            ]

            for selector in expand_selectors:
                try:
                    expand_buttons = self.driver.find_elements(By.XPATH, selector)
                    self.logger.info(f"Найдено кнопок раскрытия ({selector}): {len(expand_buttons)}")

                    for button in expand_buttons:
                        try:
                            if button.is_displayed():
                                self.driver.execute_script("arguments[0].scrollIntoView();", button)
                                self.driver.execute_script("arguments[0].click();", button)
                                time.sleep(1)  # Увеличиваем задержку между кликами
                        except Exception as e:
                            self.logger.debug(f"Не удалось кликнуть на кнопку: {e}")
                            continue
                except Exception as e:
                    self.logger.debug(f"Ошибка поиска кнопок {selector}: {e}")
                    continue

            time.sleep(5)  # Даем время на раскрытие
            self.logger.info("Раскрытие лиг завершено")
            return True

        except Exception as e:
            self.logger.error(f"Ошибка раскрытия лиг: {e}")
            return False

    def parse_all_events(self):
        """Основной метод парсинга всех событий"""
        cache = self.load_cache()
        cache_key = f"football_{datetime.now().strftime('%Y%m%d_%H')}"

        # Проверяем кэш (обновляем раз в час)
        if cache_key in cache:
            cached_data = cache[cache_key]
            if not self.should_refresh_cache(cached_data):
                self.logger.info("Используем данные из кэша")
                # Проверяем структуру данных из кэша
                if isinstance(cached_data, dict) and 'events' in cached_data:
                    return cached_data['events']
                else:
                    self.logger.warning("Неверный формат данных в кэше, парсим заново")

        self.logger.info("Начинаем парсинг новых данных...")

        try:
            # Переходим в футбол
            if not self.navigate_to_football():
                return []

            # Раскрываем все лиги
            self.expand_all_leagues()

            # Сохраняем HTML для отладки
            debug_html_path = 'data/html/debug_page.html'
            with open(debug_html_path, 'w', encoding='utf-8') as f:
                f.write(self.driver.page_source)
            self.logger.info(f"HTML сохранен в {debug_html_path}")

            # Получаем HTML для парсинга
            html = self.driver.page_source
            soup = BeautifulSoup(html, 'html.parser')

            all_events = []

            # Ищем все целевые лиги
            for league_name in self.target_leagues:
                self.logger.info(f"Поиск событий для лиги: {league_name}")
                events = self.extract_events_for_league_improved(soup, league_name)
                all_events.extend(events)
                self.logger.info(f"Извлечено {len(events)} событий для {league_name}")

            # Если не нашли события обычным способом, пробуем альтернативный
            if not all_events:
                self.logger.info("Пробуем альтернативный метод поиска...")
                all_events = self.extract_events_alternative_method(soup)

            # Убираем дубликаты
            unique_events = self.remove_duplicates(all_events)
            self.logger.info(f"После удаления дубликатов: {len(unique_events)} уникальных событий")

            # Сохраняем в кэш в правильном формате
            cache[cache_key] = {
                'timestamp': datetime.now().isoformat(),
                'events': unique_events
            }
            self.save_cache(cache)

            self.logger.info(f"Всего извлечено {len(unique_events)} уникальных событий")
            return unique_events

        except Exception as e:
            self.logger.error(f"Ошибка при парсинге: {e}")
            import traceback
            traceback.print_exc()
            return []

    def extract_events_for_league_improved(self, soup, league_name):
        """Улучшенный метод извлечения событий для лиги"""
        events = []

        try:
            # Ищем все элементы, которые могут содержать название лиги
            possible_league_selectors = [
                'div.table-component-text--Tjj3g',
                'div.table-component-title--h9hH5',
                'div[class*="table-component"][class*="text"]',
                'div[class*="table-component"][class*="title"]'
            ]

            league_element = None
            for selector in possible_league_selectors:
                elements = soup.select(selector)
                for element in elements:
                    if league_name in element.get_text():
                        league_element = element
                        self.logger.info(f"Найдена лига: {element.get_text(strip=True)}")
                        break
                if league_element:
                    break

            if not league_element:
                self.logger.warning(f"Лига '{league_name}' не найдена")
                return events

            # Находим родительский контейнер турнира
            tournament_container = league_element.find_parent('div', class_=lambda x: x and 'table-component' in str(x))
            if not tournament_container:
                # Если не нашли по классу, ищем ближайший родительский div
                tournament_container = league_element.find_parent('div')

            if tournament_container:
                # Ищем все события в этом контейнере и следующих братьях
                events = self.find_events_in_container(tournament_container, league_name)

        except Exception as e:
            self.logger.error(f"Ошибка извлечения событий для лиги {league_name}: {e}")

        return events

    def find_events_in_container(self, container, league_name):
        """Ищет события в контейнере и его соседях"""
        events = []

        try:
            # Ищем в текущем контейнере
            current_events = self.extract_events_from_element(container, league_name)
            events.extend(current_events)

            # Ищем в следующих элементах (братьях)
            next_sibling = container.find_next_sibling()
            siblings_checked = 0

            while next_sibling and siblings_checked < 10:  # Ограничиваем поиск
                sibling_events = self.extract_events_from_element(next_sibling, league_name)
                events.extend(sibling_events)

                # Проверяем, не наткнулись ли на следующую лигу
                if next_sibling.find('div', class_='table-component-text--Tjj3g'):
                    break

                next_sibling = next_sibling.find_next_sibling()
                siblings_checked += 1

        except Exception as e:
            self.logger.error(f"Ошибка поиска событий в контейнере: {e}")

        return events

    def extract_events_from_element(self, element, league_name):
        """Извлекает события из элемента"""
        events = []

        try:
            # Ищем все ссылки с событиями
            event_links = element.find_all('a', class_='sport-event__name--YAs00')

            for event_link in event_links:
                event_data = self.parse_event_from_link(event_link, league_name)
                if event_data:
                    events.append(event_data)

            # Также ищем события в других возможных контейнерах
            event_containers = element.find_all('div', class_=lambda x: x and any(
                cls in str(x) for cls in ['table-row', 'event-row', 'sport-event']))

            for container in event_containers:
                event_link = container.find('a', class_='sport-event__name--YAs00')
                if event_link:
                    event_data = self.parse_event_from_link(event_link, league_name)
                    if event_data:
                        events.append(event_data)

        except Exception as e:
            self.logger.debug(f"Ошибка извлечения событий из элемента: {e}")

        return events

    def parse_event_from_link(self, event_link, league_name):
        """Парсит событие из ссылки"""
        try:
            match_name = event_link.get_text(strip=True)
            if not match_name:
                return None

            # Находим родительский контейнер события
            event_container = event_link.find_parent('div', class_=lambda x: x and any(
                cls in str(x) for cls in ['table-row', 'event-row', 'sport-event']))
            if not event_container:
                event_container = event_link.find_parent('div')

            if event_container:
                odds_values = self.extract_all_odds(event_container)
                odds_structure = self.structure_odds(odds_values)

                return {
                    'league': league_name,
                    'match': match_name,
                    'odds': odds_structure,
                    'parse_time': datetime.now().isoformat(),
                    'event_id': event_link.get('href', '').split('/')[-1] if event_link.get('href') else ''
                }

        except Exception as e:
            self.logger.warning(f"Ошибка парсинга события из ссылки: {e}")

        return None

    def extract_events_alternative_method(self, soup):
        """Альтернативный метод извлечения всех событий"""
        events = []

        try:
            self.logger.info("Используем альтернативный метод поиска событий")

            # Ищем все события на странице независимо от лиги
            all_event_links = soup.find_all('a', class_='sport-event__name--YAs00')
            self.logger.info(f"Найдено всего событий на странице: {len(all_event_links)}")

            for event_link in all_event_links:
                match_name = event_link.get_text(strip=True)
                if not match_name:
                    continue

                # Определяем лигу по контексту
                league_name = self.determine_league_for_event(event_link)
                if league_name in self.target_leagues:
                    event_container = event_link.find_parent('div')
                    if event_container:
                        odds_values = self.extract_all_odds(event_container)
                        odds_structure = self.structure_odds(odds_values)

                        events.append({
                            'league': league_name,
                            'match': match_name,
                            'odds': odds_structure,
                            'parse_time': datetime.now().isoformat(),
                            'event_id': event_link.get('href', '').split('/')[-1] if event_link.get('href') else ''
                        })

        except Exception as e:
            self.logger.error(f"Ошибка альтернативного метода: {e}")

        return events

    def determine_league_for_event(self, event_element):
        """Определяет лигу для события по контексту"""
        try:
            # Поднимаемся по DOM чтобы найти заголовок лиги
            parent = event_element.parent
            for _ in range(10):
                if not parent:
                    break

                # Ищем заголовок лиги
                league_header = parent.find_previous_sibling('div', class_='table-component-text--Tjj3g')
                if league_header:
                    header_text = league_header.get_text(strip=True)
                    for target_league in self.target_leagues:
                        if target_league in header_text:
                            return target_league

                parent = parent.parent

            # Если не нашли, возвращаем первую целевую лигу
            return self.target_leagues[0]

        except:
            return self.target_leagues[0]

    def extract_all_odds(self, event_container):
        """Извлекает все котировки из контейнера события"""
        odds_values = []

        try:
            # Ищем все элементы с котировками
            odds_elements = event_container.find_all('span', class_='value--OUKql')

            for odd_element in odds_elements:
                odd_text = odd_element.get_text(strip=True)
                if self.is_valid_odd(odd_text):
                    odds_values.append(float(odd_text))

        except Exception as e:
            self.logger.warning(f"Ошибка извлечения котировок: {e}")

        return odds_values

    def is_valid_odd(self, odd_text):
        """Проверяет валидность котировки"""
        try:
            # Убираем все нецифровые символы кроме точки
            cleaned_text = ''.join(c for c in odd_text if c.isdigit() or c == '.')
            if not cleaned_text:
                return False

            odd_value = float(cleaned_text)
            return 1.0 <= odd_value <= 100.0

        except:
            return False

    def structure_odds(self, odds_values):
        """Структурирует котировки по типам ставок"""
        structured_odds = {}

        # Основные исходы
        if len(odds_values) >= 3:
            structured_odds['П1'] = odds_values[0]
            structured_odds['X'] = odds_values[1]
            structured_odds['П2'] = odds_values[2]

        # Дополнительные котировки
        if len(odds_values) > 3:
            additional_odds = odds_values[3:]
            for i, odd in enumerate(additional_odds):
                structured_odds[f'котировка_{i + 4}'] = odd

        return structured_odds

    def remove_duplicates(self, events):
        """Удаляет дублирующиеся события"""
        seen = set()
        unique_events = []

        for event in events:
            # Создаем уникальный ключ на основе лиги и названия матча
            event_key = f"{event['league']}_{event['match']}"

            if event_key not in seen:
                seen.add(event_key)
                unique_events.append(event)

        return unique_events

    def should_refresh_cache(self, cache_data):
        """Определяет нужно ли обновлять кэш"""
        try:
            if not isinstance(cache_data, dict) or 'timestamp' not in cache_data:
                return True

            cache_time = datetime.fromisoformat(cache_data['timestamp'])
            current_time = datetime.now()
            return (current_time - cache_time).total_seconds() > self.config.get('cache_duration', 3600)
        except:
            return True

    def save_to_json(self, events, filename='football_events.json'):
        """Сохраняет данные в JSON"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(events, f, ensure_ascii=False, indent=2)
            self.logger.info(f"Данные сохранены в {filename}")
        except Exception as e:
            self.logger.error(f"Ошибка сохранения JSON: {e}")

    def save_to_csv(self, events, filename='football_events.csv'):
        """Сохраняет данные в CSV"""
        if not events:
            self.logger.warning("Нет данных для сохранения в CSV")
            return

        try:
            # Создаем flattened структуру для CSV
            flattened_data = []
            for event in events:
                flat_event = {
                    'league': event.get('league', ''),
                    'match': event.get('match', ''),
                    'event_id': event.get('event_id', ''),
                    'parse_time': event.get('parse_time', '')
                }

                # Добавляем котировки
                if 'odds' in event and isinstance(event['odds'], dict):
                    for key, value in event['odds'].items():
                        flat_event[key] = value

                flattened_data.append(flat_event)

            # Определяем все поля
            all_fields = set()
            for event in flattened_data:
                all_fields.update(event.keys())

            fieldnames = sorted(all_fields)

            # Сохраняем в CSV
            with open(filename, 'w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(flattened_data)

            self.logger.info(f"Данные сохранены в {filename}")

        except Exception as e:
            self.logger.error(f"Ошибка сохранения CSV: {e}")
            import traceback
            traceback.print_exc()

    def close(self):
        """Закрывает драйвер"""
        try:
            if hasattr(self, 'driver'):
                self.driver.quit()
                self.logger.info("WebDriver закрыт")
        except Exception as e:
            self.logger.error(f"Ошибка закрытия драйвера: {e}")