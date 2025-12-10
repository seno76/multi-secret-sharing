"""
Ядро схемы разделения мультисекретов.
Реализует математику схемы и работу с файлами секретов/долей.
"""

import os
import random
from typing import List, Optional, Callable, Set
from pathlib import Path

from .galois_field import GaloisField
from .prime_generator import find_suitable_prime


class MultiSecretSharingCore:
    """
    Ядро схемы разделения мультисекрета.
    Без UI, только математика и работа с файлами секретов/долей.
    """
    
    # Предустановки размера простого числа
    PRIME_BITS_FAST = 256      # Быстро (~5 мс), для тестирования
    PRIME_BITS_BALANCED = 512  # Баланс скорости и безопасности (~20 мс)
    PRIME_BITS_SECURE = 1024   # Высокая безопасность (~50 мс с gmpy2)
    PRIME_BITS_MAX = 2048      # Максимальная безопасность (~200 мс)
    
    def __init__(self, min_prime_bits: int = 1024):
        """
        Инициализация ядра схемы.
        
        Args:
            min_prime_bits: Минимальный размер простого числа в битах.
                           Рекомендуемые значения:
                           - 256: быстро, для тестов
                           - 512: баланс скорости/безопасности  
                           - 1024: стандартная безопасность (по умолчанию)
                           - 2048: высокая безопасность
        """
        # Параметры схемы
        self._n: int = 0  # число участников
        self._t: int = 0  # порог
        self._q: int = 0  # модуль поля GF(q)
        self._field: Optional[GaloisField] = None
        self._min_prime_bits: int = min_prime_bits
        
        self._secret_count: int = 0
        
        # Флаги состояния (для "продолжить сеанс")
        self._data_loaded: bool = False
        self._shares_generated: bool = False
        
        # Данные схемы
        self._secrets: List[int] = []  # s_k
        self._alpha: List[int] = []  # идентификаторы участников
        self._beta: List[int] = []  # метки секретов beta_k
        self._participant_shares: List[List[int]] = []  # коэффициенты f_i(x)
        
        self._secret_file_names: List[str] = []
        
        # Функция логирования
        self._log_callback: Optional[Callable[[str], None]] = None
    
    # ========== Свойства ==========
    
    @property
    def n(self) -> int:
        """Количество участников."""
        return self._n
    
    @property
    def t(self) -> int:
        """Порог."""
        return self._t
    
    @property
    def q(self) -> int:
        """Модуль поля GF(q)."""
        return self._q
    
    @property
    def min_prime_bits(self) -> int:
        """Минимальный размер простого числа в битах."""
        return self._min_prime_bits
    
    @min_prime_bits.setter
    def min_prime_bits(self, value: int):
        """Установить минимальный размер простого числа (до загрузки секретов)."""
        if value < 64:
            raise ValueError("min_prime_bits должно быть >= 64")
        self._min_prime_bits = value
    
    @property
    def field(self) -> Optional[GaloisField]:
        """Поле Галуа."""
        return self._field
    
    @property
    def secret_count(self) -> int:
        """Количество секретов."""
        return self._secret_count
    
    @property
    def data_loaded(self) -> bool:
        """Загружены ли данные."""
        return self._data_loaded
    
    @property
    def shares_generated(self) -> bool:
        """Сгенерированы ли доли."""
        return self._shares_generated
    
    @property
    def secrets(self) -> List[int]:
        """Список секретов."""
        return self._secrets.copy()
    
    @property
    def alpha(self) -> List[int]:
        """Идентификаторы участников."""
        return self._alpha.copy()
    
    @property
    def beta(self) -> List[int]:
        """Метки секретов."""
        return self._beta.copy()
    
    @property
    def participant_shares(self) -> List[List[int]]:
        """Коэффициенты полиномов участников."""
        return [shares.copy() for shares in self._participant_shares]
    
    @property
    def secret_file_names(self) -> List[str]:
        """Имена файлов секретов."""
        return self._secret_file_names.copy()
    
    def set_log_callback(self, callback: Callable[[str], None]):
        """Устанавливает функцию обратного вызова для логирования."""
        self._log_callback = callback
    
    def _log(self, message: str):
        """Внутренний метод логирования."""
        print(message)
        if self._log_callback:
            self._log_callback(message)
    
    # ========== 1. Установка параметров и загрузка секретов ==========
    
    def set_parameters(self, n: int, t: int, secret_files: List[str]):
        """
        Задать параметры схемы и загрузить секреты из файлов.
        
        Args:
            n: Количество участников
            t: Порог
            secret_files: Список путей к файлам секретов
            
        Raises:
            ValueError: Если параметры некорректны
        """
        if n <= 0 or t <= 0:
            raise ValueError("n и t должны быть положительными")
        if t > n:
            raise ValueError("t не может быть > n")
        
        files = list(secret_files) if secret_files else []
        if len(files) == 0:
            raise ValueError("Не указано ни одного файла секрета")
        
        if len(files) > t:
            raise ValueError(
                f"Количество секретов ({len(files)}) не может превышать порог t = {t}"
            )
        
        self._n = n
        self._t = t
        
        self._secret_file_names.clear()
        self._secret_file_names.extend(files)
        
        self._load_secrets_from_files(self._secret_file_names, select_prime=True)
        
        self._data_loaded = True
        self._shares_generated = False
        
        # Сохраняем состояние (без долей, только параметры и секреты)
        self.save_state()
    
    def _load_secrets_from_files(self, filenames: List[str], select_prime: bool):
        """
        Загрузка секретов из файлов (каждый файл → один BigInteger).
        Кодирование: base-256 (*256 + byte).
        """
        self._secrets.clear()
        
        self._log("[Core] Чтение секретов из файлов...")
        
        for fname in filenames:
            if not os.path.exists(fname):
                self._log(f"  [WARN] Файл не найден: {fname}")
                continue
            
            with open(fname, 'rb') as f:
                data = f.read()
            
            if len(data) == 0:
                self._log(f"  [WARN] Пустой файл: {fname}")
                continue
            
            # Преобразуем байты в число (big-endian)
            secret = 0
            for byte in data:
                secret = secret * 256 + byte
            
            self._secrets.append(secret)
            self._log(
                f"  Прочитан секрет из \"{fname}\" -> s_{len(self._secrets)} "
                f"(байт в файле = {len(data)})"
            )
        
        if len(self._secrets) == 0:
            raise ValueError("В файлах не найдено ни одного секрета")
        
        self._secret_count = len(self._secrets)
        
        # Проверка на превышение T
        if self._secret_count > self._t:
            raise ValueError(
                f"Количество секретов ({self._secret_count}) больше порога T = {self._t}"
            )
        
        # Если секретов меньше T — дополним нулями до T
        if self._secret_count < self._t:
            self._log(
                f"[Core] Предупреждение: секретов меньше порога: {self._secret_count}, T = {self._t}. "
                f"Оставшиеся {self._t - self._secret_count} позиций будут заполнены нулями."
            )
            while len(self._secrets) < self._t:
                self._secrets.append(0)
        
        if select_prime:
            self._select_suitable_prime()
        
        self._field = GaloisField(self._q)
        
        # Приведение секретов к полю
        for i in range(len(self._secrets)):
            self._secrets[i] = self._mod_q(self._secrets[i])
        
        self._data_loaded = True
        self._log(f"[Core] Данные успешно загружены! (select_prime={select_prime})")
    
    def _mod_q(self, x: int) -> int:
        """Приведение числа по модулю Q."""
        r = x % self._q
        if r < 0:
            r += self._q
        return r
    
    def _select_suitable_prime(self):
        """
        Выбор простого q > maxSecret и >= (N + T)*10 + 10.
        Использует self._min_prime_bits для определения минимального размера.
        """
        max_secret = 0
        for s in self._secrets:
            abs_s = abs(s)
            if abs_s > max_secret:
                max_secret = abs_s
        
        bound = (self._n + self._t) * 10
        min_required = max(max_secret, bound) + 10
        
        self._q = find_suitable_prime(
            min_required, 
            min_bits=self._min_prime_bits,
            callback=self._log_callback
        )
        self._log(f"[Core] Автоматически выбрано поле: GF({self._q})")
    
    # ========== 2. Генерация случайных элементов ==========
    
    def _generate_random_big_integer(self, max_val: int) -> int:
        """
        Генерирует случайное число в диапазоне (0, max_val).
        """
        if max_val <= 1:
            raise ValueError("max должно быть > 1")
        
        max_str = str(max_val)
        length = len(max_str)
        
        while True:
            # Генерируем случайную строку цифр
            chars = []
            # Первый символ от '1' до '9'
            chars.append(str(random.randint(1, 9)))
            
            for _ in range(1, length):
                chars.append(str(random.randint(0, 9)))
            
            s = ''.join(chars)
            candidate = int(s)
            
            if 0 < candidate < max_val:
                return candidate
    
    # ========== 3. Генерация α и β ==========
    
    def _initialize_identifiers(self):
        """Генерация идентификаторов участников (alpha)."""
        self._alpha.clear()
        used: Set[int] = set()
        
        self._log("[Core] Генерация alpha (идентификаторов участников)...")
        
        for i in range(self._n):
            attempts = 0
            while True:
                candidate = self._generate_random_big_integer(self._q)
                attempts += 1
                if attempts > 100_000:
                    raise RuntimeError("Не удалось сгенерировать уникальные alpha")
                if candidate not in used:
                    break
            
            self._alpha.append(candidate)
            used.add(candidate)
    
    def _initialize_beta(self):
        """Генерация меток секретов (beta)."""
        self._beta.clear()
        used: Set[int] = set(self._alpha)
        
        self._log("[Core] Генерация beta (меток секретов)...")
        
        for i in range(self._t):
            attempts = 0
            while True:
                candidate = self._generate_random_big_integer(self._q)
                attempts += 1
                if attempts > 100_000:
                    raise RuntimeError("Не удалось сгенерировать уникальные beta")
                if candidate not in used:
                    break
            
            self._beta.append(candidate)
            used.add(candidate)
    
    # ========== 4. Lagrange-базис и полиномы участников ==========
    
    def _compute_lagrange_basis(self, idx: int) -> List[int]:
        """Вычисление базисного полинома Лагранжа."""
        if idx < 0 or idx >= self._t:
            raise IndexError("Индекс вне диапазона")
        
        result = [0] * self._t
        result[0] = 1
        
        denominator = 1
        
        for j in range(self._t):
            if j == idx:
                continue
            denominator = self._field.mul(
                denominator, 
                self._field.sub(self._beta[idx], self._beta[j])
            )
        
        denominator = self._field.inv(denominator)
        
        for j in range(self._t):
            if j == idx:
                continue
            
            temp = result.copy()
            
            # result(x) <- x * result(x)
            for k in range(self._t - 1, 0, -1):
                result[k] = temp[k - 1]
            result[0] = 0
            
            # result(x) -= beta_j * temp(x)
            for k in range(self._t):
                result[k] = self._field.sub(
                    result[k], 
                    self._field.mul(self._beta[j], temp[k])
                )
        
        for k in range(self._t):
            result[k] = self._field.mul(result[k], denominator)
        
        return result
    
    def _evaluate_polynomial(self, coeffs: List[int], x: int) -> int:
        """Вычисление значения полинома в точке x (схема Горнера)."""
        result = 0
        for i in range(len(coeffs) - 1, -1, -1):
            result = self._field.add(
                self._field.mul(result, x),
                coeffs[i]
            )
        return result
    
    def _generate_participant_shares(self):
        """Генерация долей участников."""
        # L-полиномы для каждого секрета (случайные)
        l_polynomials: List[List[int]] = []
        for k in range(self._t):
            poly = [0] * self._t
            poly[0] = self._secrets[k]  # свободный член = секрет
            for j in range(1, self._t):
                poly[j] = self._generate_random_big_integer(self._q)
            l_polynomials.append(poly)
        
        # Полиномы Лагранжа для меток beta
        lagrange_polynomials: List[List[int]] = []
        for i in range(self._t):
            lagrange_polynomials.append(self._compute_lagrange_basis(i))
        
        self._participant_shares.clear()
        for i in range(self._n):
            fi = [0] * self._t
            
            for k in range(self._t):
                lk_at_alpha = self._evaluate_polynomial(l_polynomials[k], self._alpha[i])
                
                for j in range(self._t):
                    term = self._field.mul(lagrange_polynomials[k][j], lk_at_alpha)
                    fi[j] = self._field.add(fi[j], term)
            
            self._participant_shares.append(fi)
    
    # ========== 5. Публичные методы генерации и восстановления ==========
    
    def generate_shares(self):
        """Генерация долей для всех участников."""
        if len(self._secrets) == 0:
            raise RuntimeError("Сначала вызови set_parameters и загрузку секретов")
        
        self._alpha.clear()
        self._beta.clear()
        self._participant_shares.clear()
        
        self._initialize_identifiers()
        self._initialize_beta()
        self._generate_participant_shares()
        
        self._shares_generated = True
        
        self._log("[Core] Доли участников успешно сгенерированы.")
        
        # Сохраняем доли в отдельные файлы и фиксируем состояние
        self.save_shares_to_files("shares")
        self.save_state()
    
    def recover_secret(self, secret_index: int, participant_indices: List[int]) -> int:
        """
        Восстановление секрета по списку участников.
        
        Args:
            secret_index: Номер секрета (1-based)
            participant_indices: Список номеров участников (1-based)
            
        Returns:
            Восстановленный секрет
        """
        if secret_index < 1 or secret_index > self._t:
            raise ValueError("Неверный индекс секрета")
        if not participant_indices or len(participant_indices) == 0:
            raise ValueError("Не указано ни одного участника")
        
        k = len(participant_indices)
        
        y = []  # alpha_i
        z = []  # f_i(beta_s)
        
        beta_s = self._beta[secret_index - 1]
        
        for idx in participant_indices:
            if idx < 1 or idx > self._n:
                raise ValueError(f"Неверный номер участника: {idx}")
            
            actual = idx - 1
            y.append(self._alpha[actual])
            z.append(self._evaluate_polynomial(self._participant_shares[actual], beta_s))
        
        result = 0
        
        for i in range(k):
            term = z[i]
            
            for j in range(k):
                if j == i:
                    continue
                
                num = y[j]
                den = self._field.sub(y[j], y[i])
                frac = self._field.div(num, den)
                term = self._field.mul(term, frac)
            
            result = self._field.add(result, term)
        
        return result
    
    # ========== 6. Экспорт и восстановление из файла ==========
    
    def export_shares_for_recovery(
        self, 
        secret_index: int, 
        participant_indices: List[int], 
        output_filename: str
    ):
        """
        Экспорт долей для восстановления секрета в файл.
        В файл пишутся строки "alpha,z" по одной на участника.
        """
        if secret_index < 1 or secret_index > self._t:
            raise ValueError("Неверный индекс секрета")
        if not participant_indices or len(participant_indices) == 0:
            raise ValueError("Не указано ни одного участника")
        
        beta_s = self._beta[secret_index - 1]
        
        with open(output_filename, 'w', encoding='utf-8') as f:
            for idx in participant_indices:
                if idx < 1 or idx > self._n:
                    raise ValueError(f"Неверный номер участника: {idx}")
                
                actual = idx - 1
                a = self._alpha[actual]
                z = self._evaluate_polynomial(self._participant_shares[actual], beta_s)
                
                f.write(f"{a},{z}\n")
    
    def recover_secret_from_recovery_file(self, recovery_file_path: str) -> int:
        """
        Восстановление секрета из файла с точками (alpha,z).
        Требуется, чтобы Field (Q) уже был известен (из состояния).
        """
        if not os.path.exists(recovery_file_path):
            raise FileNotFoundError(f"Файл с точками для восстановления не найден: {recovery_file_path}")
        
        alphas = []
        zs = []
        
        with open(recovery_file_path, 'r', encoding='utf-8') as f:
            for raw in f:
                line = raw.strip()
                if not line:
                    continue
                
                # Пропускаем заголовки/метаданные
                if line.startswith("q=") or \
                   line.startswith("secretIndex=") or \
                   line.startswith("beta_s=") or \
                   line.lower() == "alpha,z":
                    continue
                
                parts = line.split(',')
                if len(parts) < 2:
                    continue
                
                try:
                    a = int(parts[0].strip())
                    z = int(parts[1].strip())
                    alphas.append(a)
                    zs.append(z)
                except ValueError:
                    continue
        
        k = len(alphas)
        if k == 0:
            raise ValueError("В файле нет ни одной корректной точки (α,z)")
        
        result = 0
        
        for i in range(k):
            term = zs[i]
            
            for j in range(k):
                if j == i:
                    continue
                
                num = alphas[j]
                den = self._field.sub(alphas[j], alphas[i])
                frac = self._field.div(num, den)
                term = self._field.mul(term, frac)
            
            result = self._field.add(result, term)
        
        return result
    
    # ========== 7. Экспорт долей участников по файлам ==========
    
    def save_shares_to_files(self, folder: str = "shares"):
        """
        Сохранить доли участников в отдельные файлы:
        shares/share_1.txt, ..., shares/share_N.txt
        """
        Path(folder).mkdir(parents=True, exist_ok=True)
        
        for i in range(self._n):
            path = os.path.join(folder, f"share_{i + 1}.txt")
            with open(path, 'w', encoding='utf-8') as f:
                f.write(f"alpha={self._alpha[i]}\n")
                f.write(f"q={self._q}\n")
                f.write("beta=" + ",".join(str(b) for b in self._beta) + "\n")
                f.write("coeffs=" + ",".join(str(c) for c in self._participant_shares[i]) + "\n")
        
        self._log(f"[Core] Доли участников сохранены в папке \"{folder}\".")
    
    # ========== 8. Сохранение и загрузка состояния ==========
    
    def save_state(self, folder: str = "state"):
        """Сохранение состояния схемы в файл."""
        Path(folder).mkdir(parents=True, exist_ok=True)
        path = os.path.join(folder, "state.txt")
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write(f"n={self._n}\n")
            f.write(f"t={self._t}\n")
            f.write(f"q={self._q}\n")
            f.write(f"dataLoaded={1 if self._data_loaded else 0}\n")
            f.write(f"sharesGenerated={1 if self._shares_generated else 0}\n")
            f.write("secretFiles=" + " ".join(self._secret_file_names) + "\n")
            f.write("beta=" + ",".join(str(b) for b in self._beta) + "\n")
    
    def load_state(self, folder: str = "state"):
        """Загрузка состояния схемы из файла."""
        path = os.path.join(folder, "state.txt")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Файл состояния не найден: {path}")
        
        self._n = 0
        self._t = 0
        self._q = 0
        self._secret_file_names.clear()
        self._beta.clear()
        
        data_loaded_flag = False
        shares_generated_flag = False
        
        with open(path, 'r', encoding='utf-8') as f:
            for raw in f:
                line = raw.strip()
                if not line:
                    continue
                
                eq = line.find('=')
                if eq <= 0:
                    continue
                
                key = line[:eq].strip()
                value = line[eq + 1:].strip()
                
                if key == "n":
                    self._n = int(value)
                elif key == "t":
                    self._t = int(value)
                elif key == "q":
                    self._q = int(value)
                elif key == "dataLoaded":
                    data_loaded_flag = (value == "1")
                elif key == "sharesGenerated":
                    shares_generated_flag = (value == "1")
                elif key == "secretFiles":
                    if value:
                        parts = value.split()
                        self._secret_file_names.extend(parts)
                elif key == "beta":
                    self._beta.clear()
                    if value:
                        parts = value.split(',')
                        for p in parts:
                            p = p.strip()
                            if p:
                                self._beta.append(int(p))
        
        if self._q <= 1:
            raise ValueError("Некорректное значение Q в файле состояния")
        
        # Поле
        self._field = GaloisField(self._q)
        
        if data_loaded_flag and len(self._secret_file_names) > 0:
            # Повторно читаем секреты (без выбора нового простого)
            self._load_secrets_from_files(self._secret_file_names, select_prime=False)
            self._data_loaded = True
        else:
            self._data_loaded = False
        
        self._participant_shares.clear()
        self._alpha.clear()
        self._shares_generated = False
        
        if shares_generated_flag:
            shares_folder = "shares"
            
            for i in range(self._n):
                share_path = os.path.join(shares_folder, f"share_{i + 1}.txt")
                if os.path.exists(share_path):
                    self._load_share_from_file(i, share_path)
                else:
                    self._log(f"[Core] [WARN] Файл доли не найден: {share_path}")
            
            if len(self._alpha) == self._n and len(self._participant_shares) == self._n:
                self._shares_generated = True
        
        self._log("[Core] Состояние загружено из файла state/state.txt")
    
    def _load_share_from_file(self, index: int, path: str):
        """Загрузка доли участника из файла."""
        alpha_val = None
        q_from_file = None
        coeffs = None
        beta_from_file = None
        
        with open(path, 'r', encoding='utf-8') as f:
            for raw in f:
                line = raw.strip()
                if not line:
                    continue
                
                eq = line.find('=')
                if eq <= 0:
                    continue
                
                key = line[:eq].strip()
                value = line[eq + 1:].strip()
                
                if key == "alpha":
                    alpha_val = int(value)
                elif key == "q":
                    q_from_file = int(value)
                elif key == "beta":
                    beta_from_file = [int(p.strip()) for p in value.split(',') if p.strip()]
                elif key == "coeffs":
                    coeffs = [int(p.strip()) for p in value.split(',') if p.strip()]
        
        if q_from_file is not None and self._q == 0:
            self._q = q_from_file
            self._field = GaloisField(self._q)
        elif q_from_file is not None and self._q != q_from_file:
            self._log(f"[Core] [WARN] q в файле {path} отличается от текущего Q. Используется Q из state.")
        
        # Расширяем списки при необходимости
        while len(self._alpha) <= index:
            self._alpha.append(0)
        while len(self._participant_shares) <= index:
            self._participant_shares.append([])
        
        if alpha_val is not None:
            self._alpha[index] = alpha_val
        if coeffs is not None:
            self._participant_shares[index] = coeffs
        
        if beta_from_file is not None and len(self._beta) == 0:
            self._beta.clear()
            self._beta.extend(beta_from_file)
    
    # ========== 9. Сохранение BigInteger в бинарный файл ==========
    
    @staticmethod
    def save_big_integer_to_binary_file(value: int, filename: str):
        """
        Сохранение большого целого числа в бинарный файл.
        
        Args:
            value: Неотрицательное целое число
            filename: Имя файла для сохранения
        """
        if value < 0:
            raise ValueError("Для секрета ожидается неотрицательное значение")
        
        if value == 0:
            with open(filename, 'wb') as f:
                pass  # пустой файл
            return
        
        # Преобразуем число в байты (big-endian)
        bytes_reversed = []
        tmp = value
        
        while tmp > 0:
            bytes_reversed.append(tmp % 256)
            tmp //= 256
        
        bytes_reversed.reverse()
        
        with open(filename, 'wb') as f:
            f.write(bytes(bytes_reversed))


