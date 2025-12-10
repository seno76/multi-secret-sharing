"""
Тесты для модуля prime_generator.
"""

import pytest
import sys
import os

# Добавляем путь к src
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.prime_generator import (
    get_bit_length,
    is_probable_prime,
    find_suitable_prime,
    SMALL_PRIMES
)


class TestGetBitLength:
    """Тесты функции get_bit_length."""
    
    def test_zero(self):
        """Битовая длина нуля."""
        assert get_bit_length(0) == 0
    
    def test_negative(self):
        """Битовая длина отрицательного числа."""
        assert get_bit_length(-5) == 0
    
    def test_one(self):
        """Битовая длина единицы."""
        assert get_bit_length(1) == 1
    
    def test_power_of_two(self):
        """Битовая длина степеней двойки."""
        assert get_bit_length(2) == 2   # 10
        assert get_bit_length(4) == 3   # 100
        assert get_bit_length(8) == 4   # 1000
        assert get_bit_length(16) == 5  # 10000
    
    def test_various_numbers(self):
        """Битовая длина различных чисел."""
        assert get_bit_length(7) == 3   # 111
        assert get_bit_length(15) == 4  # 1111
        assert get_bit_length(255) == 8 # 11111111
    
    def test_large_number(self):
        """Битовая длина большого числа."""
        large = 2**1000
        assert get_bit_length(large) == 1001


class TestIsProbablePrime:
    """Тесты теста Миллера-Рабина."""
    
    def test_small_primes(self):
        """Проверка малых простых чисел."""
        for p in SMALL_PRIMES:
            assert is_probable_prime(p), f"{p} должно быть простым"
    
    def test_small_composites(self):
        """Проверка малых составных чисел."""
        composites = [4, 6, 8, 9, 10, 12, 14, 15, 16, 18, 20, 21, 22, 24, 25]
        for c in composites:
            assert not is_probable_prime(c), f"{c} должно быть составным"
    
    def test_negative_and_small(self):
        """Проверка отрицательных и малых чисел."""
        assert not is_probable_prime(-1)
        assert not is_probable_prime(0)
        assert not is_probable_prime(1)
    
    def test_medium_primes(self):
        """Проверка средних простых чисел."""
        primes = [101, 103, 107, 109, 113, 127, 131, 137, 139, 149]
        for p in primes:
            assert is_probable_prime(p), f"{p} должно быть простым"
    
    def test_carmichael_numbers(self):
        """Проверка чисел Кармайкла (псевдопростые)."""
        # Числа Кармайкла - составные числа, которые проходят тест Ферма
        # Но тест Миллера-Рабина должен их отсеять с высокой вероятностью
        carmichael = [561, 1105, 1729, 2465]
        for c in carmichael:
            # С большим количеством раундов должны быть определены как составные
            assert not is_probable_prime(c, rounds=64), f"{c} - число Кармайкла, должно быть составным"
    
    def test_mersenne_primes(self):
        """Проверка чисел Мерсенна."""
        # Известные простые Мерсенна: 2^p - 1
        mersenne_exponents = [2, 3, 5, 7, 13, 17, 19]
        for p in mersenne_exponents:
            m = (1 << p) - 1
            assert is_probable_prime(m), f"M_{p} = {m} должно быть простым"
    
    def test_large_prime(self):
        """Проверка большого простого числа."""
        # Известное большое простое число
        large_prime = 104729  # 10000-е простое число
        assert is_probable_prime(large_prime)


class TestFindSuitablePrime:
    """Тесты функции поиска подходящего простого числа."""
    
    def test_basic_search(self):
        """Базовый поиск простого числа."""
        prime = find_suitable_prime(100, min_bits=8)
        assert prime > 100
        assert is_probable_prime(prime)
    
    def test_min_bits_constraint(self):
        """Проверка ограничения на минимальное количество бит."""
        min_bits = 16
        prime = find_suitable_prime(10, min_bits=min_bits)
        
        assert get_bit_length(prime) >= min_bits
        assert is_probable_prime(prime)
    
    def test_greater_than_min_value(self):
        """Простое число должно быть больше min_value."""
        min_value = 12345
        prime = find_suitable_prime(min_value, min_bits=8)
        
        assert prime > min_value
        assert is_probable_prime(prime)
    
    def test_large_min_value(self):
        """Поиск с большим минимальным значением."""
        min_value = 10**10
        prime = find_suitable_prime(min_value, min_bits=8)
        
        assert prime > min_value
        assert is_probable_prime(prime)
    
    def test_callback_called(self):
        """Проверка вызова callback функции."""
        callback_messages = []
        
        def callback(msg):
            callback_messages.append(msg)
        
        prime = find_suitable_prime(100, min_bits=16, callback=callback)
        
        assert len(callback_messages) >= 2  # Начало и конец поиска
        assert is_probable_prime(prime)
    
    def test_deterministic_for_same_input(self):
        """Результат должен быть детерминированным для одного и того же входа."""
        # На самом деле результат зависит только от min_value и min_bits,
        # поэтому для одинаковых входов результат должен быть одинаковым
        prime1 = find_suitable_prime(100, min_bits=16)
        prime2 = find_suitable_prime(100, min_bits=16)
        
        assert prime1 == prime2


class TestPrimalityEdgeCases:
    """Граничные случаи для теста простоты."""
    
    def test_prime_squared(self):
        """Квадраты простых чисел должны быть составными."""
        primes = [2, 3, 5, 7, 11, 13]
        for p in primes:
            assert not is_probable_prime(p * p), f"{p}^2 = {p*p} должно быть составным"
    
    def test_product_of_primes(self):
        """Произведения простых чисел должны быть составными."""
        assert not is_probable_prime(2 * 3)
        assert not is_probable_prime(3 * 5)
        assert not is_probable_prime(7 * 11)
        assert not is_probable_prime(13 * 17)
    
    def test_even_numbers_except_two(self):
        """Все чётные числа кроме 2 должны быть составными."""
        for n in range(4, 100, 2):
            assert not is_probable_prime(n), f"{n} - чётное, должно быть составным"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


