"""
Модуль для работы с полем Галуа GF(q).
Операции выполняются по модулю простого числа q.
"""


class GaloisField:
    """
    Поле GF(q) над целыми числами произвольной точности.
    Все операции выполняются по модулю q.
    """
    
    def __init__(self, prime: int):
        """
        Инициализация поля Галуа.
        
        Args:
            prime: Простое число - модуль поля
            
        Raises:
            ValueError: Если prime <= 1
        """
        if prime <= 1:
            raise ValueError("Модуль q должен быть простым и > 1")
        self._q = prime
    
    @property
    def q(self) -> int:
        """Возвращает модуль поля."""
        return self._q
    
    def _mod(self, x: int) -> int:
        """Приведение числа к диапазону [0, q-1]."""
        r = x % self._q
        if r < 0:
            r += self._q
        return r
    
    def add(self, a: int, b: int) -> int:
        """Сложение в поле: (a + b) mod q"""
        return self._mod(a + b)
    
    def sub(self, a: int, b: int) -> int:
        """Вычитание в поле: (a - b) mod q"""
        return self._mod(a - b)
    
    def mul(self, a: int, b: int) -> int:
        """Умножение в поле: (a * b) mod q"""
        return self._mod(a * b)
    
    def inv(self, a: int) -> int:
        """
        Мультипликативный обратный элемент в поле.
        Использует расширенный алгоритм Евклида.
        
        Args:
            a: Число для обращения
            
        Returns:
            Обратный элемент a^(-1) mod q
            
        Raises:
            ZeroDivisionError: Если a == 0
            ValueError: Если элемент не обратим (НОД != 1)
        """
        a = self._mod(a)
        if a == 0:
            raise ZeroDivisionError("Нельзя обратить 0 в поле GF(q)")
        
        # Расширенный алгоритм Евклида
        t, new_t = 0, 1
        r, new_r = self._q, a
        
        while new_r != 0:
            quotient = r // new_r
            t, new_t = new_t, t - quotient * new_t
            r, new_r = new_r, r - quotient * new_r
        
        if r > 1:
            raise ValueError("Элемент не обратим (НОД != 1)")
        
        if t < 0:
            t += self._q
        
        return t
    
    def div(self, a: int, b: int) -> int:
        """
        Деление в поле: a / b = a * b^(-1) mod q
        
        Args:
            a: Делимое
            b: Делитель
            
        Returns:
            Результат деления в поле
            
        Raises:
            ZeroDivisionError: Если b == 0
        """
        if b == 0:
            raise ZeroDivisionError("Деление на ноль")
        return self.mul(a, self.inv(b))
    
    def pow(self, base: int, exp: int) -> int:
        """
        Возведение в степень в поле с использованием быстрого возведения.
        
        Args:
            base: Основание
            exp: Показатель степени (неотрицательный)
            
        Returns:
            base^exp mod q
        """
        if exp < 0:
            # Для отрицательных степеней: a^(-n) = (a^(-1))^n
            return self.pow(self.inv(base), -exp)
        
        result = 1
        base = self._mod(base)
        
        while exp > 0:
            if exp & 1:
                result = self.mul(result, base)
            exp >>= 1
            base = self.mul(base, base)
        
        return result


