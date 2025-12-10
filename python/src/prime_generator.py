"""
Модуль для генерации простых чисел.
Использует оптимизированный тест Миллера-Рабина с предварительной фильтрацией.
"""

import random
import time
import math
from typing import Optional, List, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
import os

# Пробуем импортировать gmpy2 для ускоренной арифметики
try:
    import gmpy2
    HAS_GMPY2 = True
    _GMPY2_RNG = gmpy2.random_state(int(time.time() * 1000))
except ImportError:
    HAS_GMPY2 = False
    _GMPY2_RNG = None

# Небольшой кэш найденных простых по разряду, чтобы не искать повторно
_PRIME_CACHE: dict[int, int] = {}


def _generate_small_primes(limit: int = 10000) -> List[int]:
    """Генерирует список малых простых чисел через сито Эратосфена."""
    if limit < 2:
        return []
    sieve = [True] * (limit + 1)
    sieve[0] = sieve[1] = False
    for i in range(2, int(limit**0.5) + 1):
        if sieve[i]:
            for j in range(i * i, limit + 1, i):
                sieve[j] = False
    return [i for i, is_prime in enumerate(sieve) if is_prime]


# Расширенный список малых простых для быстрой отсечки (1229 простых до 10000)
SMALL_PRIMES = _generate_small_primes(10000)
SMALL_PRIMES_SET = frozenset(SMALL_PRIMES)

# Продукты малых простых для сверхбыстрой проверки через НОД
# Группируем так, чтобы произведение помещалось в 64 бита для эффективности
_PRIME_PRODUCTS = [
    2 * 3 * 5 * 7 * 11 * 13 * 17 * 19 * 23,           # ~223 млн
    29 * 31 * 37 * 41 * 43 * 47,                       # ~52 млн
    53 * 59 * 61 * 67 * 71 * 73,                       # ~962 млн
    79 * 83 * 89 * 97 * 101 * 103,                     # ~6.4 млрд
    107 * 109 * 113 * 127 * 131,                       # ~2.1 млрд
]


def get_bit_length(x: int) -> int:
    """
    Вычисляет длину числа в битах.
    
    Args:
        x: Число для анализа
        
    Returns:
        Количество бит в числе
    """
    if x <= 0:
        return 0
    return x.bit_length()


def _gcd(a: int, b: int) -> int:
    """Быстрый НОД через math.gcd (оптимизирован в C)."""
    return math.gcd(a, b)


def _passes_small_prime_test(n: int) -> bool:
    """
    Быстрая проверка делимости на малые простые через НОД.
    Возвращает True если число НЕ делится ни на одно малое простое.
    """
    if n < 2:
        return False
    if n in SMALL_PRIMES_SET:
        return True
    if n % 2 == 0:
        return False
    
    # Сверхбыстрая проверка через НОД с продуктами малых простых
    for prod in _PRIME_PRODUCTS:
        if _gcd(n, prod) != 1:
            return False
    
    # Проверка делимости на остальные малые простые (> 131)
    for p in SMALL_PRIMES:
        if p <= 131:
            continue
        if n % p == 0:
            return False
    
    return True


def _miller_rabin_test(n: int, a: int, d: int, s: int) -> bool:
    """
    Один раунд теста Миллера-Рабина.
    
    Args:
        n: Проверяемое число
        a: Свидетель
        d: n-1 = 2^s * d
        s: Степень двойки
        
    Returns:
        True если число прошло тест (вероятно простое)
    """
    x = pow(a, d, n)
    
    if x == 1 or x == n - 1:
        return True
    
    for _ in range(s - 1):
        x = pow(x, 2, n)
        if x == n - 1:
            return True
        if x == 1:
            return False
    
    return False


def is_probable_prime(n: int, rounds: int = 15) -> bool:
    """
    Оптимизированный вероятностный тест Миллера-Рабина.
    
    Args:
        n: Число для проверки
        rounds: Количество раундов теста (по умолчанию 15 - достаточно для криптографии)
        
    Returns:
        True если число вероятно простое, False если составное
    """
    if n < 2:
        return False
    
    # Используем gmpy2 если доступен - это самый быстрый вариант
    if HAS_GMPY2:
        return gmpy2.is_prime(n, rounds)
    
    # Быстрая проверка малых простых
    if not _passes_small_prime_test(n):
        return False
    
    if n < 10000:
        return True  # Все числа < 10000 прошедшие тест - простые (покрыто SMALL_PRIMES)
    
    # Представляем n-1 = 2^s * d, где d нечётное
    d = n - 1
    s = (d & -d).bit_length() - 1  # Быстрый подсчёт trailing zeros
    d >>= s
    
    # Детерминированные свидетели для чисел до определённого размера
    if n < 2047:
        witnesses = [2]
    elif n < 1373653:
        witnesses = [2, 3]
    elif n < 9080191:
        witnesses = [31, 73]
    elif n < 25326001:
        witnesses = [2, 3, 5]
    elif n < 3215031751:
        witnesses = [2, 3, 5, 7]
    elif n < 4759123141:
        witnesses = [2, 7, 61]
    elif n < 1122004669633:
        witnesses = [2, 13, 23, 1662803]
    elif n < 2152302898747:
        witnesses = [2, 3, 5, 7, 11]
    elif n < 3474749660383:
        witnesses = [2, 3, 5, 7, 11, 13]
    elif n < 341550071728321:
        witnesses = [2, 3, 5, 7, 11, 13, 17]
    elif n < 3825123056546413051:
        witnesses = [2, 3, 5, 7, 11, 13, 17, 19, 23]
    else:
        # Для очень больших чисел - фиксированный набор + случайные
        witnesses = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]
        extra_needed = max(0, rounds - len(witnesses))
        if extra_needed > 0:
            witnesses.extend(random.sample(range(41, min(n - 1, 1000)), min(extra_needed, 100)))
    
    # Проверка всеми свидетелями
    for a in witnesses:
        if a >= n:
            continue
        if not _miller_rabin_test(n, a, d, s):
            return False
    
    return True


def _generate_random_odd(lower: int, upper: int) -> int:
    """Генерирует случайное нечётное число в диапазоне [lower, upper]."""
    # Убеждаемся что границы нечётные
    if lower % 2 == 0:
        lower += 1
    if upper % 2 == 0:
        upper -= 1
    
    if lower > upper:
        return lower
    
    # Количество нечётных чисел в диапазоне
    count = (upper - lower) // 2 + 1
    idx = random.randint(0, count - 1)
    return lower + idx * 2


def _sieve_block(start: int, block_size: int) -> List[int]:
    """
    Применяет сито к блоку нечётных чисел начиная с start.
    
    Args:
        start: Начальное нечётное число
        block_size: Количество нечётных чисел в блоке
        
    Returns:
        Список кандидатов, прошедших сито
    """
    # Инициализируем массив: True = потенциально простое
    sieve = [True] * block_size
    
    # Отсеиваем числа, делящиеся на малые простые
    for p in SMALL_PRIMES:
        if p == 2:
            continue  # Все числа нечётные
        
        # Находим индекс первого числа в блоке, делящегося на p
        # start + 2*idx ≡ 0 (mod p)
        # idx ≡ -start/2 (mod p)
        remainder = start % p
        if remainder == 0:
            first_idx = 0
        else:
            # Нужно найти наименьший idx >= 0 такой что (start + 2*idx) % p == 0
            # start + 2*idx ≡ 0 (mod p)
            # 2*idx ≡ -start (mod p)
            # idx ≡ (-start) * inverse(2, p) (mod p)
            inv2 = pow(2, -1, p)  # Обратный к 2 по модулю p
            first_idx = ((-remainder) * inv2) % p
        
        # Отмечаем все кратные p
        for idx in range(first_idx, block_size, p):
            sieve[idx] = False
    
    # Собираем кандидатов
    return [start + 2 * idx for idx in range(block_size) if sieve[idx]]


def find_suitable_prime(
    min_value: int,
    min_bits: int = 1024,
    rounds: int = 15,
    callback: Optional[callable] = None,
    use_parallel: bool = True,
    use_random_search: bool = True
) -> int:
    """
    Находит простое число q > min_value с битовой длиной >= max(min_bits, bitlen(min_value)+1).
    
    Оптимизации:
    - gmpy2.next_prime() - сверхбыстрый поиск на C (если доступен)
    - Случайный поиск вместо последовательного
    - Предварительная фильтрация через сито
    
    Args:
        min_value: Минимальное значение для простого числа
        min_bits: Минимальная длина в битах (по умолчанию 1024)
        rounds: Количество раундов теста Миллера-Рабина
        callback: Функция обратного вызова для логирования (опционально)
        use_parallel: Использовать параллельную проверку (по умолчанию True)
        use_random_search: Использовать случайный поиск (по умолчанию True)
        
    Returns:
        Простое число, удовлетворяющее условиям
    """
    start_time = time.time()
    
    bit_len_min = get_bit_length(min_value)
    target_bits = max(min_bits, bit_len_min + 1)
    
    # Нижняя граница
    lower_bound = max(min_value + 1, 1 << (target_bits - 1))
    
    log_msg = f"[PrimeGenerator] Поиск q, target_bits={target_bits}"
    if HAS_GMPY2:
        log_msg += " (gmpy2.next_prime - быстрый режим)"
    if callback:
        callback(log_msg)
    print(log_msg)

    # Кэш: если уже находили простое этой битности, и оно подходит
    cached = _PRIME_CACHE.get(target_bits)
    if cached and cached > min_value:
        if callback:
            callback(f"[PrimeGenerator] Использован кэшированный q ({target_bits} бит)")
        print(f"[PrimeGenerator] Использован кэшированный q ({target_bits} бит)")
        return cached
    
    # =====================================================
    # СВЕРХБЫСТРЫЙ РЕЖИМ: gmpy2
    # =====================================================
    if HAS_GMPY2:
        # Для ОЧЕНЬ больших чисел (>2048 бит) next_prime медленный
        # Используем вероятностную генерацию: случайные числа + is_prime()
        if target_bits > 2048:
            log_msg = f"[PrimeGenerator] Большое число ({target_bits} бит), вероятностная генерация"
            if callback:
                callback(log_msg)
            print(log_msg)
            
            attempts = 0
            # По теореме о простых числах: плотность простых ≈ 1/ln(n)
            # Для числа битности b: среднее количество попыток ≈ b * ln(2) ≈ 0.693*b
            
            while attempts < 100000:
                # Генерируем случайное нечётное число нужной битности
                if _GMPY2_RNG is not None:
                    candidate = gmpy2.mpz_urandomb(_GMPY2_RNG, target_bits)
                else:
                    candidate = gmpy2.mpz(random.getrandbits(target_bits))
                
                candidate |= (1 << (target_bits - 1))  # Старший бит = 1 (гарантия битности)
                candidate |= 1  # Нечётное
                
                # Убеждаемся что >= lower_bound
                if candidate < lower_bound:
                    candidate = lower_bound
                    if candidate % 2 == 0:
                        candidate += 1
                
                # Быстрая проверка на простоту (для больших чисел 10-15 раундов достаточно)
                if gmpy2.is_prime(candidate, 10):
                    candidate = int(candidate)
                    _PRIME_CACHE[target_bits] = candidate
                    
                    elapsed = time.time() - start_time
                    log_msg = f"[PrimeGenerator] Найдено q ({target_bits} бит) за {int(elapsed * 1000)} ms, попыток: {attempts + 1}"
                    if callback:
                        callback(log_msg)
                    print(log_msg)
                    return candidate
                
                attempts += 1
                
                # Логирование прогресса каждые 50 попыток
                if attempts % 50 == 0:
                    elapsed = time.time() - start_time
                    rate = attempts / elapsed if elapsed > 0 else 0
                    log_msg = f"[PrimeGenerator] Прогресс: {attempts} попыток, {int(elapsed)} сек ({rate:.1f}/сек)"
                    if callback:
                        callback(log_msg)
                    print(log_msg)
            
            raise RuntimeError(f"Не удалось найти простое за {attempts} попыток")
        
        # Для средних чисел (<=2048 бит) используем next_prime
        start_val = lower_bound
        if use_random_search and _GMPY2_RNG is not None:
            rand_bits = gmpy2.mpz_urandomb(_GMPY2_RNG, target_bits)
            rand_bits |= 1
            rand_bits |= (1 << (target_bits - 1))
            start_val = max(start_val, int(rand_bits))

        candidate = int(gmpy2.next_prime(start_val - 1))
        
        elapsed = time.time() - start_time
        actual_bits = get_bit_length(candidate)
        log_msg = f"[PrimeGenerator] Найдено q ({actual_bits} бит) за {int(elapsed * 1000)} ms"
        if callback:
            callback(log_msg)
        print(log_msg)
        _PRIME_CACHE[target_bits] = candidate
        return candidate
    
    # =====================================================
    # FALLBACK: Python реализация (если gmpy2 недоступен)
    # =====================================================
    upper_bound = (1 << target_bits) - 1
    
    if lower_bound % 2 == 0:
        lower_bound += 1
    
    checked = 0
    num_workers = min(os.cpu_count() or 4, 8)
    block_size = 5000
    
    if use_random_search:
        batch_size = num_workers * 5
        
        while True:
            random_starts = [
                _generate_random_odd(lower_bound, upper_bound - block_size * 2)
                for _ in range(batch_size)
            ]
            
            all_candidates = []
            for rs in random_starts:
                candidates = _sieve_block(rs, min(block_size, (upper_bound - rs) // 2 + 1))
                all_candidates.extend(candidates[:20])
            
            if not all_candidates:
                continue
            
            if use_parallel and num_workers > 1 and len(all_candidates) > 1:
                with ThreadPoolExecutor(max_workers=num_workers) as executor:
                    futures = {
                        executor.submit(is_probable_prime, c, rounds): c 
                        for c in all_candidates
                    }
                    
                    for future in as_completed(futures):
                        candidate = futures[future]
                        checked += 1
                        try:
                            if future.result():
                                for f in futures:
                                    f.cancel()
                                
                                elapsed = time.time() - start_time
                                actual_bits = get_bit_length(candidate)
                                log_msg = f"[PrimeGenerator] Найдено q ({actual_bits} бит) за {int(elapsed * 1000)} ms, проверено: {checked}"
                                if callback:
                                    callback(log_msg)
                                print(log_msg)
                                return candidate
                        except Exception:
                            pass
            else:
                for candidate in all_candidates:
                    checked += 1
                    if is_probable_prime(candidate, rounds):
                        elapsed = time.time() - start_time
                        actual_bits = get_bit_length(candidate)
                        log_msg = f"[PrimeGenerator] Найдено q ({actual_bits} бит) за {int(elapsed * 1000)} ms, проверено: {checked}"
                        if callback:
                            callback(log_msg)
                        print(log_msg)
                        _PRIME_CACHE[target_bits] = candidate
                        return candidate
    else:
        current = lower_bound
        batch_size = num_workers * 20
        
        while current <= upper_bound:
            candidates = _sieve_block(current, min(block_size, (upper_bound - current) // 2 + 1))
            
            if not candidates:
                current += block_size * 2
                continue
            
            batch = candidates[:batch_size]
            
            if use_parallel and num_workers > 1 and len(batch) > 1:
                with ThreadPoolExecutor(max_workers=num_workers) as executor:
                    futures = {
                        executor.submit(is_probable_prime, c, rounds): c 
                        for c in batch
                    }
                    
                    for future in as_completed(futures):
                        candidate = futures[future]
                        checked += 1
                        try:
                            if future.result():
                                for f in futures:
                                    f.cancel()
                                
                                elapsed = time.time() - start_time
                                actual_bits = get_bit_length(candidate)
                                log_msg = f"[PrimeGenerator] Найдено q ({actual_bits} бит) за {int(elapsed * 1000)} ms, проверено: {checked}"
                                if callback:
                                    callback(log_msg)
                                print(log_msg)
                                return candidate
                        except Exception:
                            pass
            else:
                for candidate in batch:
                    checked += 1
                    if is_probable_prime(candidate, rounds):
                        elapsed = time.time() - start_time
                        actual_bits = get_bit_length(candidate)
                        log_msg = f"[PrimeGenerator] Найдено q ({actual_bits} бит) за {int(elapsed * 1000)} ms, проверено: {checked}"
                        if callback:
                            callback(log_msg)
                        print(log_msg)
                        return candidate
            
            current = candidates[-1] + 2 if candidates else current + block_size * 2
    
    raise RuntimeError("Не удалось найти подходящее простое число")


