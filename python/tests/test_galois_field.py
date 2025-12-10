"""
Тесты для модуля GaloisField.
"""

import pytest
import sys
import os

# Добавляем путь к src
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.galois_field import GaloisField


class TestGaloisFieldInit:
    """Тесты инициализации поля Галуа."""
    
    def test_valid_prime(self):
        """Тест создания поля с корректным простым числом."""
        field = GaloisField(7)
        assert field.q == 7
    
    def test_large_prime(self):
        """Тест создания поля с большим простым числом."""
        large_prime = 104729  # 10000-е простое число
        field = GaloisField(large_prime)
        assert field.q == large_prime
    
    def test_invalid_prime_zero(self):
        """Тест создания поля с нулём."""
        with pytest.raises(ValueError, match="Модуль q должен быть простым и > 1"):
            GaloisField(0)
    
    def test_invalid_prime_one(self):
        """Тест создания поля с единицей."""
        with pytest.raises(ValueError, match="Модуль q должен быть простым и > 1"):
            GaloisField(1)
    
    def test_invalid_prime_negative(self):
        """Тест создания поля с отрицательным числом."""
        with pytest.raises(ValueError, match="Модуль q должен быть простым и > 1"):
            GaloisField(-7)


class TestGaloisFieldAddition:
    """Тесты сложения в поле Галуа."""
    
    @pytest.fixture
    def field(self):
        return GaloisField(7)
    
    def test_simple_add(self, field):
        """Простое сложение без переполнения."""
        assert field.add(2, 3) == 5
    
    def test_add_with_overflow(self, field):
        """Сложение с переполнением модуля."""
        assert field.add(5, 4) == 2  # (5 + 4) % 7 = 2
    
    def test_add_zero(self, field):
        """Сложение с нулём."""
        assert field.add(3, 0) == 3
        assert field.add(0, 5) == 5
    
    def test_add_negative(self, field):
        """Сложение с отрицательным числом."""
        assert field.add(-3, 5) == 2  # (-3 + 5) % 7 = 2
    
    def test_add_commutativity(self, field):
        """Проверка коммутативности сложения."""
        assert field.add(3, 5) == field.add(5, 3)


class TestGaloisFieldSubtraction:
    """Тесты вычитания в поле Галуа."""
    
    @pytest.fixture
    def field(self):
        return GaloisField(7)
    
    def test_simple_sub(self, field):
        """Простое вычитание без отрицательного результата."""
        assert field.sub(5, 3) == 2
    
    def test_sub_with_negative_result(self, field):
        """Вычитание с отрицательным промежуточным результатом."""
        assert field.sub(3, 5) == 5  # (3 - 5) % 7 = -2 % 7 = 5
    
    def test_sub_zero(self, field):
        """Вычитание нуля."""
        assert field.sub(4, 0) == 4
    
    def test_sub_same(self, field):
        """Вычитание числа из себя."""
        assert field.sub(4, 4) == 0


class TestGaloisFieldMultiplication:
    """Тесты умножения в поле Галуа."""
    
    @pytest.fixture
    def field(self):
        return GaloisField(7)
    
    def test_simple_mul(self, field):
        """Простое умножение без переполнения."""
        assert field.mul(2, 3) == 6
    
    def test_mul_with_overflow(self, field):
        """Умножение с переполнением модуля."""
        assert field.mul(3, 4) == 5  # (3 * 4) % 7 = 12 % 7 = 5
    
    def test_mul_by_zero(self, field):
        """Умножение на ноль."""
        assert field.mul(5, 0) == 0
        assert field.mul(0, 5) == 0
    
    def test_mul_by_one(self, field):
        """Умножение на единицу."""
        assert field.mul(5, 1) == 5
        assert field.mul(1, 5) == 5
    
    def test_mul_commutativity(self, field):
        """Проверка коммутативности умножения."""
        assert field.mul(3, 5) == field.mul(5, 3)


class TestGaloisFieldInverse:
    """Тесты мультипликативного обратного в поле Галуа."""
    
    @pytest.fixture
    def field(self):
        return GaloisField(7)
    
    def test_inverse(self, field):
        """Тест нахождения обратного элемента."""
        # В GF(7): 3 * 5 = 15 % 7 = 1, поэтому inv(3) = 5
        assert field.inv(3) == 5
        # Проверяем: a * inv(a) = 1
        assert field.mul(3, field.inv(3)) == 1
    
    def test_inverse_all_elements(self, field):
        """Проверка, что для всех ненулевых элементов a * inv(a) = 1."""
        for a in range(1, 7):
            inv_a = field.inv(a)
            assert field.mul(a, inv_a) == 1, f"Ошибка для элемента {a}"
    
    def test_inverse_zero_raises(self, field):
        """Обратный элемент для нуля должен вызывать исключение."""
        with pytest.raises(ZeroDivisionError, match="Нельзя обратить 0"):
            field.inv(0)


class TestGaloisFieldDivision:
    """Тесты деления в поле Галуа."""
    
    @pytest.fixture
    def field(self):
        return GaloisField(7)
    
    def test_simple_div(self, field):
        """Простое деление."""
        # 6 / 2 = 6 * inv(2) = 6 * 4 = 24 % 7 = 3
        assert field.div(6, 2) == 3
    
    def test_div_by_one(self, field):
        """Деление на единицу."""
        assert field.div(5, 1) == 5
    
    def test_div_zero_by_nonzero(self, field):
        """Деление нуля на ненулевой элемент."""
        assert field.div(0, 3) == 0
    
    def test_div_by_zero_raises(self, field):
        """Деление на ноль должно вызывать исключение."""
        with pytest.raises(ZeroDivisionError):
            field.div(5, 0)
    
    def test_div_inverse_of_mul(self, field):
        """Проверка: (a * b) / b = a."""
        a, b = 3, 4
        product = field.mul(a, b)
        assert field.div(product, b) == a


class TestGaloisFieldPower:
    """Тесты возведения в степень в поле Галуа."""
    
    @pytest.fixture
    def field(self):
        return GaloisField(7)
    
    def test_power_zero(self, field):
        """Любое число в нулевой степени равно 1."""
        assert field.pow(5, 0) == 1
        assert field.pow(0, 0) == 1  # По соглашению 0^0 = 1
    
    def test_power_one(self, field):
        """Число в первой степени равно самому себе."""
        assert field.pow(5, 1) == 5
    
    def test_power_positive(self, field):
        """Положительные степени."""
        # 2^3 = 8 % 7 = 1
        assert field.pow(2, 3) == 1
        # 3^2 = 9 % 7 = 2
        assert field.pow(3, 2) == 2
    
    def test_power_negative(self, field):
        """Отрицательные степени (обратные элементы)."""
        # a^(-1) = inv(a)
        assert field.pow(3, -1) == field.inv(3)
        # a^(-2) = (inv(a))^2
        inv_3 = field.inv(3)
        assert field.pow(3, -2) == field.mul(inv_3, inv_3)


class TestGaloisFieldLargePrime:
    """Тесты с большим простым числом."""
    
    @pytest.fixture
    def field(self):
        # Большое простое число
        return GaloisField(1000000007)
    
    def test_large_operations(self, field):
        """Тест операций с большими числами."""
        a = 123456789
        b = 987654321
        
        # Сложение
        sum_ab = field.add(a, b)
        assert 0 <= sum_ab < field.q
        
        # Умножение
        prod_ab = field.mul(a, b)
        assert 0 <= prod_ab < field.q
        
        # Обратный элемент
        inv_a = field.inv(a)
        assert field.mul(a, inv_a) == 1
    
    def test_large_power(self, field):
        """Тест больших степеней."""
        # Малая теорема Ферма: a^(p-1) = 1 (mod p)
        a = 12345
        assert field.pow(a, field.q - 1) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


