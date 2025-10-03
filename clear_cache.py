import os

def clear_cache():
    cache_file = 'data/cache/fonbet_cache.pkl'
    if os.path.exists(cache_file):
        os.remove(cache_file)
        print("✅ Кэш очищен")
    else:
        print("ℹ️ Файл кэша не найден")

if __name__ == "__main__":
    clear_cache()