# Конфигурационные параметры
CONFIG = {
    'base_url': 'https://fon.bet/sports',
    'target_leagues': ['Англия. Премьер-Лига', 'Испания. Примера Дивизион'],
    'headless': False,  # Временно отключаем для отладки
    'cache_duration': 3600,  # 1 час в секундах
    'wait_timeout': 20,
    'output_formats': ['json', 'csv']
}