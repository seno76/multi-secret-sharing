"""
Тесты для модуля MultiSecretSharingCore.
"""

import pytest
import sys
import os
import tempfile
import shutil

# Добавляем путь к src
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.multi_secret_sharing_core import MultiSecretSharingCore
from src.galois_field import GaloisField


class TestMultiSecretSharingCoreInit:
    """Тесты инициализации ядра."""
    
    def test_default_state(self):
        """Проверка начального состояния."""
        core = MultiSecretSharingCore()
        
        assert core.n == 0
        assert core.t == 0
        assert core.q == 0
        assert core.field is None
        assert core.secret_count == 0
        assert not core.data_loaded
        assert not core.shares_generated
        assert len(core.secrets) == 0
        assert len(core.alpha) == 0
        assert len(core.beta) == 0
        assert len(core.participant_shares) == 0


class TestSetParameters:
    """Тесты установки параметров."""
    
    @pytest.fixture
    def temp_dir(self):
        """Создание временной директории для тестов."""
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)
    
    @pytest.fixture
    def secret_files(self, temp_dir):
        """Создание тестовых файлов секретов."""
        files = []
        for i in range(2):
            path = os.path.join(temp_dir, f"secret_{i+1}.txt")
            with open(path, 'wb') as f:
                f.write(f"Secret{i+1}".encode())
            files.append(path)
        return files
    
    def test_valid_parameters(self, secret_files, temp_dir):
        """Тест с корректными параметрами."""
        core = MultiSecretSharingCore()
        
        # Меняем рабочую директорию для сохранения состояния
        old_cwd = os.getcwd()
        os.chdir(temp_dir)
        
        try:
            core.set_parameters(5, 3, secret_files)
            
            assert core.n == 5
            assert core.t == 3
            assert core.data_loaded
            assert not core.shares_generated
            assert core.secret_count == 2
        finally:
            os.chdir(old_cwd)
    
    def test_invalid_n(self, secret_files):
        """Тест с некорректным n."""
        core = MultiSecretSharingCore()
        
        with pytest.raises(ValueError, match="n и t должны быть положительными"):
            core.set_parameters(0, 3, secret_files)
    
    def test_invalid_t(self, secret_files):
        """Тест с некорректным t."""
        core = MultiSecretSharingCore()
        
        with pytest.raises(ValueError, match="n и t должны быть положительными"):
            core.set_parameters(5, 0, secret_files)
    
    def test_t_greater_than_n(self, secret_files):
        """Тест когда t > n."""
        core = MultiSecretSharingCore()
        
        with pytest.raises(ValueError, match="t не может быть > n"):
            core.set_parameters(3, 5, secret_files)
    
    def test_no_secret_files(self):
        """Тест без файлов секретов."""
        core = MultiSecretSharingCore()
        
        with pytest.raises(ValueError, match="Не указано ни одного файла секрета"):
            core.set_parameters(5, 3, [])
    
    def test_too_many_secrets(self, temp_dir):
        """Тест когда секретов больше порога t."""
        core = MultiSecretSharingCore()
        
        # Создаём 5 файлов секретов
        files = []
        for i in range(5):
            path = os.path.join(temp_dir, f"secret_{i+1}.txt")
            with open(path, 'wb') as f:
                f.write(f"Secret{i+1}".encode())
            files.append(path)
        
        with pytest.raises(ValueError, match="Количество секретов .* не может превышать порог"):
            core.set_parameters(5, 3, files)  # t=3, но 5 файлов


class TestGenerateAndRecoverSecret:
    """Тесты генерации долей и восстановления секретов."""
    
    @pytest.fixture
    def temp_dir(self):
        """Создание временной директории для тестов."""
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)
    
    @pytest.fixture
    def core_with_secrets(self, temp_dir):
        """Ядро с загруженными секретами."""
        # Создаём файлы секретов
        files = []
        secrets_data = [b"SecretA", b"SecretB"]
        for i, data in enumerate(secrets_data):
            path = os.path.join(temp_dir, f"secret_{i+1}.txt")
            with open(path, 'wb') as f:
                f.write(data)
            files.append(path)
        
        core = MultiSecretSharingCore()
        
        old_cwd = os.getcwd()
        os.chdir(temp_dir)
        
        try:
            core.set_parameters(5, 3, files)
        finally:
            os.chdir(old_cwd)
        
        return core, temp_dir
    
    def test_generate_shares(self, core_with_secrets):
        """Тест генерации долей."""
        core, temp_dir = core_with_secrets
        
        old_cwd = os.getcwd()
        os.chdir(temp_dir)
        
        try:
            core.generate_shares()
            
            assert core.shares_generated
            assert len(core.alpha) == 5
            assert len(core.beta) == 3
            assert len(core.participant_shares) == 5
            
            # Каждый полином должен иметь t коэффициентов
            for shares in core.participant_shares:
                assert len(shares) == 3
        finally:
            os.chdir(old_cwd)
    
    def test_recover_secret_exact_threshold(self, core_with_secrets):
        """Восстановление секрета с точным количеством участников (t)."""
        core, temp_dir = core_with_secrets
        
        old_cwd = os.getcwd()
        os.chdir(temp_dir)
        
        try:
            core.generate_shares()
            
            # Восстанавливаем первый секрет с участниками 1, 2, 3
            recovered = core.recover_secret(1, [1, 2, 3])
            
            # Должен совпасть с исходным секретом
            original = core.secrets[0]
            assert recovered == original
        finally:
            os.chdir(old_cwd)
    
    def test_recover_secret_more_than_threshold(self, core_with_secrets):
        """Восстановление секрета с количеством участников > t."""
        core, temp_dir = core_with_secrets
        
        old_cwd = os.getcwd()
        os.chdir(temp_dir)
        
        try:
            core.generate_shares()
            
            # Восстанавливаем с 4 участниками (больше t=3)
            recovered = core.recover_secret(1, [1, 2, 3, 4])
            
            original = core.secrets[0]
            assert recovered == original
        finally:
            os.chdir(old_cwd)
    
    def test_recover_different_participants(self, core_with_secrets):
        """Восстановление секрета разными группами участников."""
        core, temp_dir = core_with_secrets
        
        old_cwd = os.getcwd()
        os.chdir(temp_dir)
        
        try:
            core.generate_shares()
            
            original = core.secrets[0]
            
            # Разные группы участников должны дать один результат
            groups = [[1, 2, 3], [2, 3, 4], [3, 4, 5], [1, 3, 5]]
            
            for group in groups:
                recovered = core.recover_secret(1, group)
                assert recovered == original, f"Группа {group} дала неверный результат"
        finally:
            os.chdir(old_cwd)
    
    def test_recover_second_secret(self, core_with_secrets):
        """Восстановление второго секрета."""
        core, temp_dir = core_with_secrets
        
        old_cwd = os.getcwd()
        os.chdir(temp_dir)
        
        try:
            core.generate_shares()
            
            recovered = core.recover_secret(2, [1, 2, 3])
            original = core.secrets[1]
            
            assert recovered == original
        finally:
            os.chdir(old_cwd)
    
    def test_invalid_secret_index(self, core_with_secrets):
        """Тест с некорректным индексом секрета."""
        core, temp_dir = core_with_secrets
        
        old_cwd = os.getcwd()
        os.chdir(temp_dir)
        
        try:
            core.generate_shares()
            
            with pytest.raises(ValueError, match="Неверный индекс секрета"):
                core.recover_secret(0, [1, 2, 3])
            
            with pytest.raises(ValueError, match="Неверный индекс секрета"):
                core.recover_secret(10, [1, 2, 3])
        finally:
            os.chdir(old_cwd)
    
    def test_invalid_participant_index(self, core_with_secrets):
        """Тест с некорректным индексом участника."""
        core, temp_dir = core_with_secrets
        
        old_cwd = os.getcwd()
        os.chdir(temp_dir)
        
        try:
            core.generate_shares()
            
            with pytest.raises(ValueError, match="Неверный номер участника"):
                core.recover_secret(1, [0, 2, 3])
            
            with pytest.raises(ValueError, match="Неверный номер участника"):
                core.recover_secret(1, [1, 2, 10])
        finally:
            os.chdir(old_cwd)


class TestExportAndRecoverFromFile:
    """Тесты экспорта и восстановления из файла."""
    
    @pytest.fixture
    def temp_dir(self):
        """Создание временной директории для тестов."""
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)
    
    @pytest.fixture
    def core_with_shares(self, temp_dir):
        """Ядро с сгенерированными долями."""
        # Создаём файлы секретов
        files = []
        for i in range(2):
            path = os.path.join(temp_dir, f"secret_{i+1}.txt")
            with open(path, 'wb') as f:
                f.write(f"TestSecret{i+1}XYZ".encode())
            files.append(path)
        
        core = MultiSecretSharingCore()
        
        old_cwd = os.getcwd()
        os.chdir(temp_dir)
        
        try:
            core.set_parameters(5, 3, files)
            core.generate_shares()
        finally:
            os.chdir(old_cwd)
        
        return core, temp_dir
    
    def test_export_and_recover(self, core_with_shares):
        """Тест экспорта долей в файл и восстановления."""
        core, temp_dir = core_with_shares
        
        recovery_file = os.path.join(temp_dir, "recovery.txt")
        
        # Экспортируем доли для секрета 1
        core.export_shares_for_recovery(1, [1, 2, 3], recovery_file)
        
        # Проверяем, что файл создан
        assert os.path.exists(recovery_file)
        
        # Восстанавливаем из файла
        recovered = core.recover_secret_from_recovery_file(recovery_file)
        
        # Сравниваем с оригиналом
        original = core.secrets[0]
        assert recovered == original
    
    def test_export_minimal_participants(self, core_with_shares):
        """Экспорт с минимальным количеством участников."""
        core, temp_dir = core_with_shares
        
        recovery_file = os.path.join(temp_dir, "recovery_min.txt")
        
        # Экспортируем только t участников
        core.export_shares_for_recovery(1, [2, 4, 5], recovery_file)
        
        recovered = core.recover_secret_from_recovery_file(recovery_file)
        original = core.secrets[0]
        
        assert recovered == original


class TestSaveAndLoadState:
    """Тесты сохранения и загрузки состояния."""
    
    @pytest.fixture
    def temp_dir(self):
        """Создание временной директории для тестов."""
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)
    
    def test_save_and_load_state(self, temp_dir):
        """Тест сохранения и загрузки состояния."""
        # Создаём файлы секретов
        files = []
        for i in range(2):
            path = os.path.join(temp_dir, f"secret_{i+1}.txt")
            with open(path, 'wb') as f:
                f.write(f"StateTestSecret{i+1}".encode())
            files.append(path)
        
        # Создаём первое ядро и генерируем доли
        core1 = MultiSecretSharingCore()
        
        old_cwd = os.getcwd()
        os.chdir(temp_dir)
        
        try:
            core1.set_parameters(5, 3, files)
            core1.generate_shares()
            
            # Сохраняем состояние
            core1.save_state()
            
            # Запоминаем данные
            original_n = core1.n
            original_t = core1.t
            original_q = core1.q
            original_secrets = core1.secrets
            original_alpha = core1.alpha
            original_beta = core1.beta
            
            # Создаём новое ядро и загружаем состояние
            core2 = MultiSecretSharingCore()
            core2.load_state()
            
            # Проверяем, что данные совпадают
            assert core2.n == original_n
            assert core2.t == original_t
            assert core2.q == original_q
            assert core2.data_loaded
            assert core2.shares_generated
            
            # Проверяем, что секреты можно восстановить
            recovered = core2.recover_secret(1, [1, 2, 3])
            assert recovered == original_secrets[0]
        finally:
            os.chdir(old_cwd)


class TestBinaryFileSave:
    """Тесты сохранения в бинарный файл."""
    
    @pytest.fixture
    def temp_dir(self):
        """Создание временной директории."""
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)
    
    def test_save_zero(self, temp_dir):
        """Сохранение нуля."""
        path = os.path.join(temp_dir, "zero.bin")
        MultiSecretSharingCore.save_big_integer_to_binary_file(0, path)
        
        with open(path, 'rb') as f:
            data = f.read()
        
        assert len(data) == 0
    
    def test_save_small_number(self, temp_dir):
        """Сохранение маленького числа."""
        path = os.path.join(temp_dir, "small.bin")
        value = 255  # один байт
        MultiSecretSharingCore.save_big_integer_to_binary_file(value, path)
        
        with open(path, 'rb') as f:
            data = f.read()
        
        assert data == b'\xff'
    
    def test_save_large_number(self, temp_dir):
        """Сохранение большого числа."""
        path = os.path.join(temp_dir, "large.bin")
        value = 0x123456789ABCDEF
        MultiSecretSharingCore.save_big_integer_to_binary_file(value, path)
        
        with open(path, 'rb') as f:
            data = f.read()
        
        # Восстанавливаем число и проверяем
        restored = 0
        for byte in data:
            restored = restored * 256 + byte
        
        assert restored == value
    
    def test_save_negative_raises(self, temp_dir):
        """Сохранение отрицательного числа должно вызывать исключение."""
        path = os.path.join(temp_dir, "negative.bin")
        
        with pytest.raises(ValueError, match="неотрицательное"):
            MultiSecretSharingCore.save_big_integer_to_binary_file(-1, path)


class TestPolynomialEvaluation:
    """Тесты вычисления полиномов."""
    
    def test_evaluate_constant(self):
        """Вычисление константного полинома."""
        core = MultiSecretSharingCore()
        core._q = 7
        core._field = GaloisField(7)
        
        # f(x) = 5
        coeffs = [5]
        
        assert core._evaluate_polynomial(coeffs, 0) == 5
        assert core._evaluate_polynomial(coeffs, 1) == 5
        assert core._evaluate_polynomial(coeffs, 3) == 5
    
    def test_evaluate_linear(self):
        """Вычисление линейного полинома."""
        core = MultiSecretSharingCore()
        core._q = 7
        core._field = GaloisField(7)
        
        # f(x) = 2 + 3x в GF(7)
        coeffs = [2, 3]
        
        # f(0) = 2
        assert core._evaluate_polynomial(coeffs, 0) == 2
        # f(1) = 2 + 3 = 5
        assert core._evaluate_polynomial(coeffs, 1) == 5
        # f(2) = 2 + 6 = 8 % 7 = 1
        assert core._evaluate_polynomial(coeffs, 2) == 1
    
    def test_evaluate_quadratic(self):
        """Вычисление квадратичного полинома."""
        core = MultiSecretSharingCore()
        core._q = 7
        core._field = GaloisField(7)
        
        # f(x) = 1 + 2x + 3x^2 в GF(7)
        coeffs = [1, 2, 3]
        
        # f(0) = 1
        assert core._evaluate_polynomial(coeffs, 0) == 1
        # f(1) = 1 + 2 + 3 = 6
        assert core._evaluate_polynomial(coeffs, 1) == 6
        # f(2) = 1 + 4 + 12 = 17 % 7 = 3
        assert core._evaluate_polynomial(coeffs, 2) == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


